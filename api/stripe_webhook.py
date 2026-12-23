"""POST /api/stripe_webhook — signed Stripe events that keep paid-plan records current.

Nothing runs unless the Stripe-Signature header checks out against
STRIPE_WEBHOOK_SECRET. See api/_entitle.py for what gets stored.
"""

from http.server import BaseHTTPRequestHandler
import json
import os

try:
    from api._common import send_json
    from api import _entitle as E
except ImportError:
    from _common import send_json
    import _entitle as E

MAX = 512_000


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if not E.configured():
            return send_json(self, {"error": "not configured"}, 503)
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX:
            return send_json(self, {"error": "bad request"}, 400)
        raw = self.rfile.read(length)
        if not E.verify_signature(raw, self.headers.get("Stripe-Signature", ""), os.environ["STRIPE_WEBHOOK_SECRET"]):
            return send_json(self, {"error": "bad signature"}, 400)
        try:
            event = json.loads(raw)
            did = E.apply_event(E.Store(os.environ["BLOB_READ_WRITE_TOKEN"]), event)
        except Exception as exc:  # Stripe retries on 5xx
            print("webhook error:", type(exc).__name__)
            return send_json(self, {"error": "store failed"}, 500)
        send_json(self, {"ok": True, "did": did})
