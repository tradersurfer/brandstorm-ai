"""POST /api/login — email Log in with a one-time link.

{"action": "start", "email": ...}     emails a sign-in link if that email has a plan
{"action": "verify", "token": ...}    uses the link once, returns the plan and a device session
{"action": "session", "session": ...} current plan for a logged-in device
{"action": "checkout", "session_id": cs_...} log in once, straight back from Stripe checkout
{"action": "logout", "session": ...}  end this device's session

Emailed links ("start") are off until RESEND_API_KEY is set. Checkout returns,
sessions and log out work as soon as plan records are configured. See api/_entitle.py.
"""

from http.server import BaseHTTPRequestHandler
import os
import urllib.parse

try:
    from api._common import read_json, send_json, rate_limited
    from api import _entitle as E
except ImportError:
    from _common import read_json, send_json, rate_limited
    import _entitle as E

SITE = "https://brandstorm.jecigroup.co"


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        try:
            data = read_json(self)
        except Exception:
            return send_json(self, {"error": "bad request"}, 400)
        action = data.get("action")
        # Emailing links stays tight. A checkout return polls a few times while Stripe's
        # webhook lands, and a page checks its session, so those get more room.
        if rate_limited(self, limit=6 if action == "start" else 40):
            return send_json(self, {"error": "Too many tries. Wait a minute and try again."}, 429)
        if not E.configured():
            return send_json(self, {"error": "Log in isn't switched on yet."}, 503)
        if action == "start" and not E.login_on():
            return send_json(self, {"error": "Email log in links are coming soon.", "coming_soon": True}, 503)
        try:
            store = E.Store(os.environ["BLOB_READ_WRITE_TOKEN"])
            if action == "start":
                email = str(data.get("email", "")).strip()
                if not E.valid_email(email):
                    return send_json(self, {"error": "Enter the email you paid with."}, 400)
                token = E.start_login(store, email)
                if not token and E.read_key():
                    E.stripe_lookup(store, email, E.read_key())
                    token = E.start_login(store, email)
                if not token:
                    return send_json(self, {"sent": False, "plan": "none"})
                site = os.environ.get("SITE_URL") or SITE
                E.send_login_email(email, site + "/login?" + urllib.parse.urlencode({"token": token}))
                return send_json(self, {"sent": True})
            if action == "verify":
                got = E.finish_login(store, data.get("token"))
                if not got:
                    return send_json(self, {"error": "This link was already used or has expired. Ask for a new one."}, 400)
                plan, session = got
                return send_json(self, {"plan": plan, "features": E.FEATURES[plan], "session": session})
            if action == "checkout":
                got = E.finish_checkout(store, data.get("session_id"))
                if got == "pending":
                    return send_json(self, {"pending": True, "error": "Your payment is still on its way from Stripe."}, 404)
                if not got:
                    return send_json(self, {"error": "This checkout link was already used or is too old. Log in with your email instead."}, 400)
                plan, session = got
                return send_json(self, {"plan": plan, "features": E.FEATURES[plan], "session": session})
            if action == "logout":
                E.end_session(store, data.get("session"))
                return send_json(self, {"ok": True})
            if action == "session":
                plan = E.session_plan(store, data.get("session"))
                if plan is None:
                    return send_json(self, {"error": "Please log in again.", "expired": True}, 401)
                return send_json(self, {"plan": plan, "features": E.FEATURES[plan]})
        except Exception as exc:
            print("login error:", type(exc).__name__)
            return send_json(self, {"error": "Couldn't do that right now. Try again shortly."}, 502)
        send_json(self, {"error": "bad request"}, 400)
