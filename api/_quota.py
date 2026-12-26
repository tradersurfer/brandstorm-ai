"""Monthly name-check allowance per plan, with no sign-in and no storage.

Free:    FREE_LIMIT checks a calendar month (UTC).
Starter: STARTER_LIMIT checks a month.
Pro:     no monthly cap (the per-minute rate limit still applies).

The count lives in a small signed cookie on the visitor's own browser
(bs_q, HttpOnly, sent only to /api). The server signs it with a secret the
browser never sees, so it can't be edited to add checks. Clearing cookies
or a private window starts a fresh count: this is a fair-use nudge, not a
lock. Nothing is written on BrandStorm's side, so the promise "nothing you
search is stored" still holds and the Blob store's Hobby operation allowance
(2,000 writes a month, which paid unlock depends on) is never spent on counting.

A paid plan is looked up once (session, or payment email until email Log in
is on) and remembered in the same cookie for a day, so a check costs no
store reads most of the time.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time

try:
    from api import _entitle as E
except ImportError:  # Vercel may load the file as a top-level module
    import _entitle as E

FREE_LIMIT = 20
STARTER_LIMIT = 50
LIMITS = {"none": FREE_LIMIT, "report": FREE_LIMIT, "starter": STARTER_LIMIT, "pro": None}
COOKIE = "bs_q"
COOKIE_AGE = 40 * 24 * 3600
PLAN_TTL = 24 * 3600


def month(now: float | None = None) -> str:
    return time.strftime("%Y-%m", time.gmtime(time.time() if now is None else now))


def secret(env=os.environ) -> str:
    """Signing key derived from a server-only secret. Empty means counting is off."""
    base = env.get("BLOB_READ_WRITE_TOKEN") or env.get("STRIPE_WEBHOOK_SECRET") or ""
    return hmac.new(base.encode(), b"brandstorm-quota-cookie-v1", hashlib.sha256).hexdigest() if base else ""


def _sign(key: str, raw: str) -> str:
    return hmac.new(key.encode(), raw.encode(), hashlib.sha256).hexdigest()[:32]


def pack(key: str, data: dict) -> str:
    raw = base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).decode().rstrip("=")
    return raw + "." + _sign(key, raw)


def unpack(key: str, value: str) -> dict:
    try:
        raw, sig = str(value or "").rsplit(".", 1)
        if not hmac.compare_digest(_sign(key, raw), sig):
            return {}
        data = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def read_cookie(header: str | None) -> str:
    for part in str(header or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == COOKIE:
            return v
    return ""


def _account_id(account: dict, env) -> str:
    """Short fingerprint of what the browser claims, so a changed claim is re-checked."""
    session = account.get("session")
    if session and E.TOKEN_RE.match(str(session)):
        return "s:" + hashlib.sha256(str(session).encode()).hexdigest()[:16]
    email = str(account.get("email") or "").strip()
    if email and E.email_unlock_on(env) and E.valid_email(email):
        return "e:" + E.email_hash(email)[:16]
    return ""


def lookup_plan(account: dict, env=os.environ) -> str:
    """Plan for a session or payment email, read from the plan store. 'none' on any trouble."""
    token = env.get("BLOB_READ_WRITE_TOKEN")
    if not token:
        return "none"
    try:
        store = E.Store(token)
        session = account.get("session")
        if session and E.TOKEN_RE.match(str(session)):
            return E.session_plan(store, str(session)) or "none"
        email = str(account.get("email") or "").strip()
        if email and E.email_unlock_on(env) and E.valid_email(email):
            return E.plan_for(store, email)
    except Exception as exc:
        print("quota plan error:", type(exc).__name__)
    return "none"


class Allowance:
    """Where one browser stands this month. count() after a finished check, then cookie()."""

    def __init__(self, key: str, cookie_value: str, account=None, env=os.environ, now=None, plan_lookup=None):
        self.key = key
        self.now = time.time() if now is None else now
        self.mon = month(self.now)
        account = account if isinstance(account, dict) else {}
        data = unpack(key, cookie_value)
        acc = _account_id(account, env)
        if acc and data.get("a") == acc and self.now - float(data.get("pt") or 0) < PLAN_TTL and data.get("p") in LIMITS:
            self.plan, self.plan_at = data["p"], float(data["pt"])
        elif acc:
            self.plan, self.plan_at = (plan_lookup or lookup_plan)(account, env), self.now
        else:
            self.plan, self.plan_at = "none", 0.0
        self.acc = acc
        self.limit = LIMITS.get(self.plan, FREE_LIMIT)
        self.used = int(data.get("n") or 0) if data.get("m") == self.mon else 0

    @property
    def blocked(self) -> bool:
        return self.limit is not None and self.used >= self.limit

    def count(self) -> None:
        self.used += 1

    def info(self) -> dict:
        left = None if self.limit is None else max(self.limit - self.used, 0)
        return {"plan": self.plan, "used": self.used, "limit": self.limit, "left": left, "month": self.mon}

    def cookie(self) -> str:
        value = pack(self.key, {"m": self.mon, "n": self.used, "p": self.plan, "pt": int(self.plan_at), "a": self.acc})
        return f"{COOKIE}={value}; Path=/api; Max-Age={COOKIE_AGE}; HttpOnly; Secure; SameSite=Lax"


def blocked_message(a: Allowance) -> str:
    if a.plan == "starter":
        return (f"You've used all {a.limit} Starter checks this month. They reset on the 1st, "
                "or move up to Pro for no monthly cap.")
    return (f"You've used your {a.limit} free checks this month. They reset on the 1st, "
            "or pick a plan for more.")


def open_allowance(handler, account=None, env=os.environ):
    """Allowance for this request, or None when counting isn't set up."""
    key = secret(env)
    if not key:
        return None
    try:
        return Allowance(key, read_cookie(handler.headers.get("Cookie")), account, env)
    except Exception as exc:  # never block a check because counting broke
        print("quota error:", type(exc).__name__)
        return None


ACCOUNT_KEYS = ("session", "email")


def account_from(body: dict) -> dict:
    acc = body.get("account") if isinstance(body, dict) else None
    if not isinstance(acc, dict):
        return {}
    return {k: str(acc[k])[:200] for k in ACCOUNT_KEYS if acc.get(k)}
