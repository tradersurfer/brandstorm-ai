"""POST /api/unlock {"email": ...} — which paid plan is active for the email someone paid with.

Returns {"plan": "pro"|"starter"|"report"|"none", "features": [...]}.
The email is hashed before lookup and never stored by this endpoint.
"""

from http.server import BaseHTTPRequestHandler
import os

try:
    from api._common import read_json, send_json, rate_limited
    from api import _entitle as E
except ImportError:
    from _common import read_json, send_json, rate_limited
    import _entitle as E


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if rate_limited(self, limit=6):
            return send_json(self, {"error": "Too many tries. Wait a minute and try again."}, 429)
        if not E.configured():
            return send_json(self, {"error": "Plan unlock isn't switched on yet."}, 503)
        if not E.email_unlock_on():
            # Typing an email alone no longer switches a plan on: anyone who knows a payer's
            # email could. Plans switch on from the Stripe checkout return or an emailed link.
            return send_json(self, {"error": "Log in with the link we email you, or straight from checkout.", "login": True}, 403)
        try:
            email = str(read_json(self).get("email", "")).strip()
        except Exception:
            return send_json(self, {"error": "bad request"}, 400)
        if not E.valid_email(email):
            return send_json(self, {"error": "Enter the email you paid with."}, 400)
        try:
            store = E.Store(os.environ["BLOB_READ_WRITE_TOKEN"])
            plan = E.plan_for(store, email)
            key = E.read_key()
            if plan == "none" and key:
                # A missed webhook shouldn't lock out a payer: ask Stripe and save what it says.
                plan = E.stripe_lookup(store, email, key)
        except Exception as exc:
            print("unlock error:", type(exc).__name__)
            return send_json(self, {"error": "Couldn't check right now. Try again shortly."}, 502)
        send_json(self, {"plan": plan, "features": E.FEATURES[plan]})
