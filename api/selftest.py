"""GET /api/selftest — run the fixed first test (myCEO) from the server.

No user input: it always checks the same name, classes and states, so
it can't be used to look up anything else. Used to verify the live
tiers from Vercel's network before launch. Remove before go-live.
"""

from http.server import BaseHTTPRequestHandler

try:
    from api._common import send_json
except ImportError:
    from _common import send_json

NAME = "myCEO"
CLASSES = ["009", "035", "041", "042"]
STATES = ["NY", "CO", "OR", "CT", "PA", "DC", "NC", "MD", "VA"]


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        from brandstorm.check import check_name
        try:
            send_json(self, check_name(NAME, classes=CLASSES, states=STATES))
        except Exception as e:
            send_json(self, {"error": f"{type(e).__name__}: {e}"}, 500)
