"""GET /api/plans — Stripe checkout links and the waitlist inbox for this deployment.

Links are Stripe Payment Links (public URLs; no key lives on the site).
Each one comes from an environment variable, so preview deployments can
carry test-mode links while production carries none (waitlist only) until
the owner says to switch real charging on.
"""

import os
import re
from http.server import BaseHTTPRequestHandler

try:
    from api._common import send_json
    from api import _entitle
except ImportError:
    from _common import send_json
    import _entitle

LINKS = {
    "starter_month": "STRIPE_LINK_STARTER_MONTH",
    "starter_year": "STRIPE_LINK_STARTER_YEAR",
    "pro_month": "STRIPE_LINK_PRO_MONTH",
    "pro_year": "STRIPE_LINK_PRO_YEAR",
    "report": "STRIPE_LINK_REPORT",
}
ALLOWED = ("https://buy.stripe.com/",)
# Inbox (or FormSubmit's private alias for it) that waitlist signups go to.
# The browser posts straight to FormSubmit, which blocks server-to-server calls.
TARGET_RE = re.compile(r"^([^@\s/]{1,64}@[^@\s/]{1,190}\.[A-Za-z]{2,24}|[A-Za-z0-9]{16,64})$")


def waitlist_target(env=os.environ) -> str:
    t = str(env.get("WAITLIST_TO", "")).strip()
    return t if TARGET_RE.match(t) else ""


def plan_links(env=os.environ) -> dict:
    out = {}
    for key, var in LINKS.items():
        url = str(env.get(var, "")).strip()
        if url.startswith(ALLOWED):
            out[key] = url
    return out


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        links = plan_links()
        send_json(self, {"links": links, "test_mode": any("/test_" in u for u in links.values()),
                         "waitlist": waitlist_target(),
                         # Paid features lock only once people can actually buy and unlock.
                         "gating": bool(links) and _entitle.configured(),
                         "login": _entitle.login_on(),
                         "email_unlock": _entitle.email_unlock_on()})
