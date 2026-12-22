"""GET /api/plans — which Stripe checkout links this deployment offers.

Links are Stripe Payment Links (public URLs; no key lives on the site).
Each one comes from an environment variable, so preview deployments can
carry test-mode links while production carries none (waitlist only) until
the owner says to switch real charging on.
"""

import os
from http.server import BaseHTTPRequestHandler

try:
    from api._common import send_json
except ImportError:
    from _common import send_json

LINKS = {
    "starter_month": "STRIPE_LINK_STARTER_MONTH",
    "starter_year": "STRIPE_LINK_STARTER_YEAR",
    "pro_month": "STRIPE_LINK_PRO_MONTH",
    "pro_year": "STRIPE_LINK_PRO_YEAR",
    "report": "STRIPE_LINK_REPORT",
}
ALLOWED = ("https://buy.stripe.com/",)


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
        send_json(self, {"links": links, "test_mode": any("/test_" in u for u in links.values())})
