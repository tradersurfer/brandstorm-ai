"""Paid-plan unlock for BrandStorm, keyed by the email someone paid with.

How it works, with no Stripe secret key on the site:
  1. Stripe sends signed webhook events (customer, subscription and
     checkout events) to /api/stripe_webhook. The signature is checked
     with STRIPE_WEBHOOK_SECRET before anything is written.
  2. Each event updates a small private record in a Vercel Blob store
     (BLOB_READ_WRITE_TOKEN). Emails are stored only as a SHA-256 hash.
  3. /api/unlock takes an email, hashes it, reads the records and says
     which plan is active: pro, starter, report (one Full Report) or none.

Records:
  email/<hash>.json  {"customers": [cus ids], "report": bool}
  cust/<cus id>.json {"email": <hash>}            (customer and checkout events)
  subs/<cus id>.json {"ids": [sub ids]}           (subscription events only)
  sub/<sub id>.json  {plan, status, end, ts}      (that subscription's events only)

Stripe sends a checkout's customer, subscription and checkout events in
the same second, and each one runs in its own function. Each record above
is written by one kind of event, so two events never overwrite each
other's data. (Dec 24 2026: the first layout kept subscriptions inside
cust/<cus>.json, and a customer event that landed at the same moment wiped
the subscription out. Old cust records with "subs" are still read.)
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://vercel.com/api/blob/"
API_VERSION = "13"
TOLERANCE = 300  # seconds a webhook signature stays valid
LIVE_STATUSES = {"active", "trialing"}
FEATURES = {
    "pro": ["library", "pdf", "projects"],
    "starter": ["library", "pdf", "projects"],  # up to 2 projects; the device keeps the count
    "report": ["pdf"],
    "none": [],
}
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,24}$")
CUS_RE = re.compile(r"^cus_[A-Za-z0-9]{6,40}$")
SUB_RE = re.compile(r"^sub_[A-Za-z0-9]{1,80}$")


# ---------- small helpers ----------
def email_hash(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


def valid_email(email) -> bool:
    return isinstance(email, str) and bool(EMAIL_RE.match(email.strip()))


def product_plans(env=os.environ) -> dict:
    """Stripe product id -> plan name, from STRIPE_PRODUCT_STARTER / _PRO."""
    out = {}
    for plan in ("starter", "pro"):
        for pid in str(env.get("STRIPE_PRODUCT_" + plan.upper(), "")).split(","):
            pid = pid.strip()
            if pid.startswith("prod_"):
                out[pid] = plan
    return out


def configured(env=os.environ) -> bool:
    return bool(env.get("BLOB_READ_WRITE_TOKEN")) and str(env.get("STRIPE_WEBHOOK_SECRET", "")).startswith("whsec_")


# ---------- Stripe signature ----------
def verify_signature(payload: bytes, header: str, secret: str, now: float | None = None) -> bool:
    """Stripe's scheme: HMAC-SHA256 of "<t>.<raw body>" with the endpoint secret."""
    if not payload or not header or not secret:
        return False
    parts = {}
    sigs = []
    for item in header.split(","):
        k, _, v = item.strip().partition("=")
        if k == "v1":
            sigs.append(v)
        elif k == "t":
            parts["t"] = v
    try:
        t = int(parts.get("t", ""))
    except ValueError:
        return False
    now = time.time() if now is None else now
    if abs(now - t) > TOLERANCE:
        return False
    expected = hmac.new(secret.encode(), f"{t}.".encode() + payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, s) for s in sigs)


# ---------- Blob store ----------
class Store:
    """Tiny private JSON store on Vercel Blob's REST API."""

    def __init__(self, token: str):
        self.token = token
        self.store_id = (token.split("_") + ["", "", "", ""])[3]

    def get(self, path: str):
        url = f"https://{self.store_id.lower()}.private.blob.vercel-storage.com/{path}?cache=0"
        req = urllib.request.Request(url, headers={"authorization": f"Bearer {self.token}"})
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise

    def put(self, path: str, data) -> None:
        body = json.dumps(data, separators=(",", ":")).encode()
        url = API + "?" + urllib.parse.urlencode({"pathname": path})
        req = urllib.request.Request(url, data=body, method="PUT", headers={
            "authorization": f"Bearer {self.token}",
            "x-api-version": API_VERSION,
            "x-vercel-blob-store-id": self.store_id,
            "x-vercel-blob-access": "private",
            "x-add-random-suffix": "0",
            "x-allow-overwrite": "1",
            "x-content-type": "application/json",
            "x-cache-control-max-age": "60",
        })
        with urllib.request.urlopen(req, timeout=8) as r:
            r.read()


class MemoryStore:
    """Same shape as Store, kept in memory (tests)."""

    def __init__(self):
        self.data = {}

    def get(self, path):
        v = self.data.get(path)
        return json.loads(v) if v is not None else None

    def put(self, path, data):
        self.data[path] = json.dumps(data)


# ---------- applying events ----------
def _link(store, h: str, cus: str | None = None, report: bool = False) -> None:
    rec = store.get(f"email/{h}.json") or {"customers": [], "report": False}
    changed = False
    if cus and cus not in rec["customers"]:
        rec["customers"] = (rec["customers"] + [cus])[-10:]
        changed = True
    if report and not rec.get("report"):
        rec["report"] = True
        changed = True
    if changed:
        store.put(f"email/{h}.json", rec)


def apply_event(store, event: dict, env=os.environ) -> str:
    """Update records for one verified Stripe event. Returns what it did."""
    etype = event.get("type", "")
    obj = (event.get("data") or {}).get("object") or {}

    if etype in ("customer.created", "customer.updated"):
        cus, email = obj.get("id", ""), obj.get("email") or ""
        if not CUS_RE.match(cus) or not valid_email(email):
            return "skipped"
        h = email_hash(email)
        old = store.get(f"cust/{cus}.json") or {}
        if old.get("email") != h:
            store.put(f"cust/{cus}.json", {**old, "email": h})
        _link(store, h, cus)
        return "customer"

    if etype.startswith("customer.subscription."):
        cus, sid = obj.get("customer", ""), obj.get("id", "")
        if not CUS_RE.match(str(cus)) or not SUB_RE.match(str(sid)):
            return "skipped"
        plans = product_plans(env)
        plan = "none"
        for item in ((obj.get("items") or {}).get("data") or []):
            price = item.get("price") or {}
            prod = price.get("product")
            prod = prod.get("id") if isinstance(prod, dict) else prod
            if plans.get(prod) == "pro" or (plans.get(prod) == "starter" and plan != "pro"):
                plan = plans[prod]
        status = "canceled" if etype.endswith(".deleted") else str(obj.get("status", ""))
        ts = int(event.get("created") or 0)
        old = store.get(f"sub/{sid}.json") or {}
        if old.get("status") == "canceled" or int(old.get("ts") or 0) > ts:
            return "stale"  # an older event arrived after a newer one
        store.put(f"sub/{sid}.json", {
            "cus": cus, "plan": plan, "status": status, "ts": ts,
            "end": obj.get("current_period_end")
            or ((obj.get("items") or {}).get("data") or [{}])[0].get("current_period_end")})
        idx = store.get(f"subs/{cus}.json") or {"ids": []}
        if sid not in idx.get("ids", []):
            idx["ids"] = (idx.get("ids", []) + [sid])[-20:]
            store.put(f"subs/{cus}.json", idx)
        return "subscription"

    if etype == "checkout.session.completed":
        details = obj.get("customer_details") or {}
        email = details.get("email") or obj.get("customer_email") or ""
        if not valid_email(email):
            return "skipped"
        h = email_hash(email)
        cus = obj.get("customer") if CUS_RE.match(str(obj.get("customer") or "")) else None
        # A one-time checkout is paid, or needs no payment when a 100%-off code covers it.
        paid_once = obj.get("mode") == "payment" and obj.get("payment_status") in ("paid", "no_payment_required")
        _link(store, h, cus, report=paid_once)
        if paid_once:
            add_report_credit(store, h, str(obj.get("id") or ""), now=float(event.get("created") or time.time()))
        # The buyer's browser comes back with this session id (Payment Link redirect
        # .../login?checkout={CHECKOUT_SESSION_ID}). Only Stripe and that browser know it,
        # so it can log that one device in once, with no email step.
        remember_checkout(store, str(obj.get("id") or ""), h, now=float(event.get("created") or time.time()))
        return "checkout"

    return "ignored"


def _subs(store, cus: str) -> list:
    """Every subscription record for a customer: new per-sub files plus any legacy ones."""
    out = []
    for sid in ((store.get(f"subs/{cus}.json") or {}).get("ids") or [])[:20]:
        if SUB_RE.match(str(sid)):
            rec = store.get(f"sub/{sid}.json")
            if rec:
                out.append(rec)
    out.extend(((store.get(f"cust/{cus}.json") or {}).get("subs") or {}).values())
    return out


def plan_for(store, email: str) -> str:
    """Best plan active for this email: pro > starter > report > none."""
    return plan_for_hash(store, email_hash(email))


def plan_for_hash(store, h: str) -> str:
    rec = store.get(f"email/{h}.json") if re.fullmatch(r"[0-9a-f]{64}", h or "") else None
    if not rec:
        return "none"
    best = "report" if rec.get("report") else "none"
    for cus in rec.get("customers", [])[:10]:
        if not CUS_RE.match(str(cus)):
            continue
        for sub in _subs(store, cus):
            if sub.get("status") in LIVE_STATUSES:
                if sub.get("plan") == "pro":
                    return "pro"
                if sub.get("plan") == "starter":
                    best = "starter"
    return best


# ---------- fallback: ask Stripe directly ----------
STRIPE_API = "https://api.stripe.com/v1/"


def read_key(env=os.environ) -> str:
    """Optional read-only Stripe key (restricted key: Customers + Subscriptions read)."""
    k = str(env.get("STRIPE_READ_KEY", "")).strip()
    return k if k.startswith(("rk_live_", "rk_test_")) else ""


def _stripe_get(key: str, path: str, params: dict):
    url = STRIPE_API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read())


def stripe_lookup(store, email: str, key: str, env=os.environ, fetch=None) -> str:
    """Find this email's customers and subscriptions in Stripe, save them, return the plan.

    Used only when the stored records show no plan (a webhook that never
    arrived or was lost). Writes the same records the webhook would.
    """
    fetch = fetch or (lambda path, params: _stripe_get(key, path, params))
    plans = product_plans(env)
    h = email_hash(email)
    seen = set()
    for addr in dict.fromkeys([email.strip(), email.strip().lower()]):
        for cus in (fetch("customers", {"email": addr, "limit": 10}).get("data") or []):
            cid = cus.get("id", "")
            if not CUS_RE.match(cid) or cid in seen:
                continue
            seen.add(cid)
            _link(store, h, cid)
            subs = fetch("subscriptions", {"customer": cid, "status": "all", "limit": 20}).get("data") or []
            for sub in subs:
                sid = sub.get("id", "")
                if not SUB_RE.match(sid):
                    continue
                apply_event(store, {"type": "customer.subscription.updated",
                                    "created": int(time.time()), "data": {"object": sub}}, env)
    return plan_for(store, email)


# ---------- email Log in (one-time link) ----------
LINK_TTL = 15 * 60               # a sign-in link works for 15 minutes, once
SESSION_TTL = 30 * 24 * 3600     # a device stays logged in for 30 days
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{30,80}$")


def email_unlock_on(env=os.environ) -> bool:
    """Old unlock: typing a payment email alone switches a plan on. Off unless the owner
    sets UNLOCK_BY_EMAIL=1, because anyone who knows a payer's email could use it."""
    return str(env.get("UNLOCK_BY_EMAIL", "")).strip() == "1" and configured(env)


def login_on(env=os.environ) -> bool:
    """Email Log in runs once a Resend key is set and plan records are configured."""
    return str(env.get("RESEND_API_KEY", "")).startswith("re_") and configured(env)


def _tok_path(kind: str, token: str) -> str:
    return f"{kind}/{hashlib.sha256(token.encode()).hexdigest()}.json"


def start_login(store, email: str, now: float | None = None) -> str | None:
    """Make a one-time sign-in token for a paying email. None when no plan is active."""
    now = time.time() if now is None else now
    h = email_hash(email)
    if plan_for_hash(store, h) == "none":
        return None
    token = secrets.token_urlsafe(32)
    store.put(_tok_path("login", token), {"h": h, "exp": int(now + LINK_TTL), "used": False})
    return token


def finish_login(store, token: str, now: float | None = None):
    """Use a sign-in token once. Returns (plan, session token) or None if it's bad, used or expired."""
    now = time.time() if now is None else now
    if not TOKEN_RE.match(str(token or "")):
        return None
    path = _tok_path("login", token)
    rec = store.get(path)
    if not rec or rec.get("used") or now > int(rec.get("exp") or 0):
        return None
    store.put(path, {**rec, "used": True, "used_at": int(now)})
    session = secrets.token_urlsafe(32)
    store.put(_tok_path("session", session), {"h": rec["h"], "exp": int(now + SESSION_TTL)})
    return plan_for_hash(store, rec["h"]), session


# ---------- log in straight back from Stripe checkout ----------
CHECKOUT_TTL = 3 * 3600          # the return link logs a device in once, within 3 hours of paying
CS_RE = re.compile(r"^cs_(live|test)_[A-Za-z0-9]{10,200}$")


def remember_checkout(store, session_id: str, h: str, now: float | None = None) -> bool:
    now = time.time() if now is None else now
    if not CS_RE.match(session_id or "") or not re.fullmatch(r"[0-9a-f]{64}", h or ""):
        return False
    path = _tok_path("checkout", session_id)
    if store.get(path):
        return False  # Stripe re-sent the event: keep the first record (and its used flag)
    store.put(path, {"h": h, "exp": int(now + CHECKOUT_TTL), "used": False})
    return True


def finish_checkout(store, session_id: str, now: float | None = None):
    """Log this device in from a Stripe checkout return. Returns (plan, session), 'pending'
    while the webhook hasn't landed yet, or None when the id is bad, used or too old."""
    now = time.time() if now is None else now
    if not CS_RE.match(str(session_id or "")):
        return None
    path = _tok_path("checkout", session_id)
    rec = store.get(path)
    if not rec:
        return "pending"
    if rec.get("used") or now > int(rec.get("exp") or 0):
        return None
    store.put(path, {**rec, "used": True, "used_at": int(now)})
    session = secrets.token_urlsafe(32)
    store.put(_tok_path("session", session), {"h": rec["h"], "exp": int(now + SESSION_TTL)})
    return plan_for_hash(store, rec["h"]), session


# ---------- Full Report credits ----------
# One paid Full Report checkout = one report credit. Credits live in their own
# record, written only by checkout events and by running a report, so a
# customer event landing in the same second can't wipe them (see Dec 24 note).
#   reports/<email hash>.json {"credits": [{"id", "ts", "used_at", "name", "reruns"}]}
# "name" is a hash of the screened name (never the name itself), used only to
# allow the one free re-run of the same name within RERUN_DAYS.
RERUN_DAYS = 7
RERUNS = 1


def _name_hash(name: str) -> str:
    return hashlib.sha256(re.sub(r"[^a-z0-9]", "", str(name or "").lower()).encode()).hexdigest()[:24]


def report_credits(store, h: str) -> list:
    if not re.fullmatch(r"[0-9a-f]{64}", h or ""):
        return []
    return list((store.get(f"reports/{h}.json") or {}).get("credits") or [])


def add_report_credit(store, h: str, session_id: str, now: float | None = None) -> bool:
    """Record one Full Report credit for a paid checkout. Re-sent events add nothing."""
    now = time.time() if now is None else now
    if not re.fullmatch(r"[0-9a-f]{64}", h or "") or not CS_RE.match(session_id or ""):
        return False
    cid = hashlib.sha256(session_id.encode()).hexdigest()[:24]
    credits = report_credits(store, h)
    if any(c.get("id") == cid for c in credits):
        return False
    credits.append({"id": cid, "ts": int(now), "used_at": None, "name": None, "reruns": 0})
    store.put(f"reports/{h}.json", {"credits": credits[-50:]})
    return True


def pick_report_credit(store, h: str, name: str, now: float | None = None):
    """(credit id, "rerun"|"new") for running this name now, or None when nothing is left.
    A free re-run of the same name within RERUN_DAYS comes before a fresh credit."""
    now = time.time() if now is None else now
    nh = _name_hash(name)
    credits = report_credits(store, h)
    for c in credits:
        if c.get("name") == nh and c.get("used_at") and now - c["used_at"] < RERUN_DAYS * 86400 \
                and int(c.get("reruns") or 0) < RERUNS:
            return c["id"], "rerun"
    for c in credits:
        if not c.get("used_at"):
            return c["id"], "new"
    return None


def spend_report_credit(store, h: str, cid: str, kind: str, name: str, now: float | None = None) -> bool:
    """Mark a credit used after a report finished. Called only on success."""
    now = time.time() if now is None else now
    credits = report_credits(store, h)
    for c in credits:
        if c.get("id") != cid:
            continue
        if kind == "rerun":
            c["reruns"] = int(c.get("reruns") or 0) + 1
        else:
            c.update(used_at=int(now), name=_name_hash(name))
        store.put(f"reports/{h}.json", {"credits": credits})
        return True
    return False


def report_status(store, h: str, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    credits = report_credits(store, h)
    left = sum(1 for c in credits if not c.get("used_at"))
    reruns = sum(1 for c in credits if c.get("used_at") and now - c["used_at"] < RERUN_DAYS * 86400
                 and int(c.get("reruns") or 0) < RERUNS)
    return {"credits_left": left, "reruns_left": reruns, "bought": len(credits)}


def session_hash(store, session: str, now: float | None = None) -> str | None:
    """Email hash behind a logged-in device, or None."""
    now = time.time() if now is None else now
    if not TOKEN_RE.match(str(session or "")):
        return None
    rec = store.get(_tok_path("session", session))
    if not rec or now > int(rec.get("exp") or 0):
        return None
    return rec.get("h")


def end_session(store, session: str, now: float | None = None) -> bool:
    """Log a device out: its session stops working at once."""
    now = time.time() if now is None else now
    if not TOKEN_RE.match(str(session or "")):
        return False
    path = _tok_path("session", session)
    rec = store.get(path)
    if not rec:
        return False
    store.put(path, {**rec, "exp": 0, "ended": int(now)})
    return True


def session_plan(store, session: str, now: float | None = None) -> str | None:
    """Current plan for a logged-in device. None when the session is unknown or expired."""
    now = time.time() if now is None else now
    if not TOKEN_RE.match(str(session or "")):
        return None
    rec = store.get(_tok_path("session", session))
    if not rec or now > int(rec.get("exp") or 0):
        return None
    return plan_for_hash(store, rec.get("h", ""))


def login_email(email: str, link: str) -> dict:
    """Resend payload for the sign-in email (plain words, one button, no tracking)."""
    text = ("Tap this link to log in to NameSift on the device you asked from:\n\n" + link +
            "\n\nIt works once and expires in 15 minutes. If you didn't ask for it, ignore this email.")
    html = ('<div style="font-family:Arial,sans-serif;font-size:16px;line-height:1.5;color:#111">'
            '<p>Tap the button to log in to NameSift on the device you asked from.</p>'
            '<p><a href="' + link + '" style="display:inline-block;background:#111;color:#ffffff;'
            'padding:12px 20px;text-decoration:none;font-weight:bold">Log in to NameSift</a></p>'
            '<p style="color:#555;font-size:14px">It works once and expires in 15 minutes. '
            'If you didn\'t ask for it, ignore this email.</p></div>')
    return {"subject": "Your NameSift log in link", "text": text, "html": html}


def send_login_email(email: str, link: str, env=os.environ) -> None:
    msg = login_email(email, link)
    body = json.dumps({
        "from": env.get("RESEND_FROM") or "NameSift <login@jecigroup.co>",
        "to": [email.strip()], "subject": msg["subject"], "text": msg["text"], "html": msg["html"],
    }).encode()
    req = urllib.request.Request("https://api.resend.com/emails", data=body, method="POST", headers={
        "authorization": "Bearer " + env["RESEND_API_KEY"], "content-type": "application/json",
        "user-agent": "brandstorm-login/1",
    })
    with urllib.request.urlopen(req, timeout=10) as r:
        r.read()
