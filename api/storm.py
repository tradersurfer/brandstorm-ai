"""POST /api/storm — generate names from a short brief and clear each one.

Body: {"industry": "...", "anchors": ["Desert Roast"], "aesthetic": ["Modern"],
       "class": "030", "states": ["AZ"], "count": 16}
Web runs are capped (24 names, no Playwright) so they finish inside a
serverless time limit. State checks here are manual links only; use
"Check a name" for open-data state lookups on a finalist.
"""

from http.server import BaseHTTPRequestHandler

try:
    from api._common import as_list, rate_limited, read_json, send_json
except ImportError:
    from _common import as_list, rate_limited, read_json, send_json

MAX_NAMES = 24


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if rate_limited(self, limit=3):
            return send_json(self, {"error": "Too many checks in a minute. Wait a moment and try again."}, 429)
        try:
            body = read_json(self)
        except Exception as e:
            return send_json(self, {"error": f"bad request: {e}"}, 400)
        anchors = as_list(body.get("anchors"), 6)
        if not anchors:
            return send_json(self, {"error": "give at least one anchor word or phrase"}, 400)
        nice_class = str(body.get("class") or "025").strip().zfill(3)
        count = max(4, min(int(body.get("count") or 16), MAX_NAMES))
        brief = {
            "industry": str(body.get("industry") or "")[:80],
            "geographic_scope": str(body.get("region") or "")[:80],
            "states": [s.upper() for s in as_list(body.get("states"), 6)],
            "brand_aesthetic": as_list(body.get("aesthetic"), 6),
            "direct_anchor_rules": {"must_include_exact_variations": anchors,
                                    "enforce_compound_structure": True},
            "candidate_batch_size": count,
            "nice_class": nice_class,
        }
        from brandstorm import generator, pipeline
        from brandstorm.check import DISCLAIMER
        try:
            names = generator.generate(brief, count=count)
            results = pipeline.run(names, nice_class=nice_class, states=brief["states"],
                                   geographic_scope=brief["geographic_scope"] or None,
                                   state_live=False)
        except Exception as e:
            return send_json(self, {"error": f"storm failed: {type(e).__name__}: {e}"}, 500)
        send_json(self, {"brief": brief, "summary": pipeline.summarize(results),
                         "results": results, "disclaimer": DISCLAIMER})
