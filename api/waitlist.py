"""POST /api/waitlist — email one waitlist signup to the owner's inbox.

Body: {"email": "you@example.com", "plan": "starter", "website": ""}
The signup is not stored here. It is passed straight to FormSubmit
(formsubmit.co), which emails it to WAITLIST_TO. The email in that inbox
is the alert. FormSubmit needs no key: the first message to a new address
sends a one-time "Activate Form" email that the owner taps once.
"website" is a honeypot field humans never see; bots that fill it get a
quiet ok and nothing is sent.
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

try:
    from api._common import rate_limited, read_json, send_json
except ImportError:
    from _common import rate_limited, read_json, send_json

EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,24}$")
PLANS = {"starter", "pro", "report", "any"}
SITE = "https://brandstorm.jecigroup.co/"


def clean(body: dict):
    """Return (email, plan) or raise ValueError with a plain message."""
    email = str(body.get("email") or "").strip()
    if not EMAIL_RE.match(email) or len(email) > 254:
        raise ValueError("Enter a real email address.")
    plan = str(body.get("plan") or "any").strip().lower()
    if plan not in PLANS:
        plan = "any"
    return email, plan


def forward(email: str, plan: str, to: str, timeout: float = 15.0) -> tuple[bool, str]:
    payload = {
        "email": email,
        "plan": plan,
        "source": "brandstorm.jecigroup.co waitlist",
        "_subject": f"New BrandStorm waitlist signup ({plan})",
        "_template": "table",
        "_captcha": "false",
        "_replyto": email,
    }
    req = urllib.request.Request(
        f"https://formsubmit.co/ajax/{to}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "Origin": SITE.rstrip("/"), "Referer": SITE,
                 "User-Agent": "Mozilla/5.0 (compatible; BrandStormWaitlist/1.0; +https://brandstorm.jecigroup.co)"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            raw = res.read()
    except urllib.error.HTTPError as e:  # FormSubmit answers some refusals with a 4xx and a JSON body
        raw = e.read()
        print(f"waitlist: formsubmit HTTP {e.code}", file=sys.stderr)
    try:
        data = json.loads(raw or b"{}")
    except ValueError:
        print(f"waitlist: formsubmit non-JSON reply ({len(raw or b'')} bytes)", file=sys.stderr)
        data = {}
    ok = str(data.get("success")).lower() == "true"
    return ok, str(data.get("message") or "")


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # never log addresses
        pass

    def do_GET(self):
        send_json(self, {"error": "POST a JSON body: {\"email\": \"...\"}"}, 405)

    def do_POST(self):
        if rate_limited(self, limit=5):
            return send_json(self, {"error": "Too many tries in a minute. Wait a moment."}, 429)
        try:
            body = read_json(self)
        except Exception:
            return send_json(self, {"error": "bad request"}, 400)
        if str(body.get("website") or "").strip():
            return send_json(self, {"ok": True})
        try:
            email, plan = clean(body)
        except ValueError as e:
            return send_json(self, {"error": str(e)}, 400)
        to = os.environ.get("WAITLIST_TO", "").strip()
        if not to:
            return send_json(self, {"error": "The waitlist isn't switched on yet. Nothing was sent."}, 503)
        try:
            ok, msg = forward(email, plan, to)
        except Exception as e:
            print(f"waitlist: relay failed {type(e).__name__}", file=sys.stderr)  # no address logged
            return send_json(self, {"error": "We couldn't send that just now. Try again in a minute."}, 502)
        if not ok:
            print(f"waitlist: formsubmit said no: {msg[:160]}", file=sys.stderr)
            # e.g. the inbox hasn't tapped FormSubmit's one-time Activate link yet
            return send_json(self, {"error": "We couldn't add you just now. Try again later.", "detail": msg[:200]}, 502)
        send_json(self, {"ok": True})
