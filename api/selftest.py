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
        if "diag" in (self.path or ""):
            return send_json(self, _diag())
        try:
            send_json(self, check_name(NAME, classes=CLASSES, states=STATES))
        except Exception as e:
            send_json(self, {"error": f"{type(e).__name__}: {e}"}, 500)


def _diag() -> dict:
    """Raw companion-API answers for the fixed test name (no alive filter)."""
    from brandstorm.clearance import http_post_json
    from brandstorm.clearance.uspto import _SEARCH_PATH, _discover_base
    base = _discover_base()
    out = {"base": base, "queries": {}}
    bodies = {
        "match_myceo": {"query": {"match": {"wordmark": "myceo"}}, "size": 5},
        "match_my_ceo": {"query": {"match": {"wordmark": "my ceo"}}, "size": 5},
        "serial": {"query": {"term": {"id": "86493100"}}, "size": 2},
    }
    for key, body in bodies.items():
        status, data, err = http_post_json(base + _SEARCH_PATH, body, timeout=20.0)
        hits = ((data or {}).get("hits") or {})
        out["queries"][key] = {
            "status": status, "error": err,
            "total": hits.get("totalValue"),
            "top_keys": sorted((data or {}).keys())[:10],
            "hits": [
                {k: (h.get("source") or {}).get(k) for k in
                 ("wordmark", "serialNumber", "id", "alive", "statusDescription",
                  "internationalClass", "registrationNumber")}
                | {"source_keys": sorted((h.get("source") or {}).keys())[:40]}
                for h in (hits.get("hits") or [])[:5]
            ],
        }
    return out
