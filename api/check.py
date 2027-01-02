"""POST /api/check — check one name across domains, USPTO, states, handles.

Body: {"name": "myCEO", "classes": ["041","035"], "states": ["DC","NC"],
       "region": "Washington, DC", "social": true}
"""

from http.server import BaseHTTPRequestHandler
import os

try:
    from api._common import as_list, rate_limited, read_json, send_json
    from api import _quota as Q
except ImportError:  # Vercel may load the file as a top-level module
    from _common import as_list, rate_limited, read_json, send_json
    import _quota as Q


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # never log request lines with names
        pass

    def do_GET(self):
        send_json(self, {"error": "POST a JSON body: {\"name\": \"...\"}"}, 405)

    def do_POST(self):
        if rate_limited(self):
            return send_json(self, {"error": "Too many checks in a minute. Wait a moment and try again."}, 429)
        try:
            body = read_json(self)
        except Exception as e:
            return send_json(self, {"error": f"bad request: {e}"}, 400)
        name = str(body.get("name") or "").strip()
        if not name or len(name) > 80:
            return send_json(self, {"error": "name is required (80 characters max)"}, 400)
        allowance = Q.open_allowance(self, Q.account_from(body))
        if allowance and allowance.blocked:
            return send_json(self, {"error": Q.blocked_message(allowance), "limit_reached": True,
                                    "usage": allowance.info()}, 402, {"Set-Cookie": allowance.cookie()})
        from brandstorm.check import check_name
        from brandstorm.deep import layers
        classes = [c.zfill(3) for c in as_list(body.get("classes"), 6) if c.isdigit()]
        layer = layers.layer_for(allowance.plan) if allowance else None
        if (str(os.environ.get("REPORT_PREVIEW_OPEN", "")).strip() == "1" and os.environ.get("VERCEL_ENV") != "production"
                and body.get("preview_layer") in ("starter", "pro")):
            layer = body["preview_layer"]  # test switch on previews only, ignored on production
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=2) as pool:
            # Paid plans' deeper checks run beside the standard check, so they add little time.
            f_deep = pool.submit(layers.run_layer, name, layer, {}, classes, layers.web_limit(layer, allowance.used if allowance else 0)) if layer else None
            try:
                result = check_name(
                    name,
                    classes=classes,
                    states=[s.upper() for s in as_list(body.get("states"), 8)],
                    geographic_scope=(str(body.get("region") or "").strip() or None),
                    social=bool(body.get("social", True)),
                )
            except Exception as e:  # report, never fake a clear
                return send_json(self, {"error": f"check failed: {type(e).__name__}: {e}"}, 500)
            if f_deep is not None:
                try:
                    result["deep"] = f_deep.result()
                except Exception as e:  # the standard check still stands
                    result["deep"] = {"layer": layer, "error": f"{type(e).__name__}: {e}"}
        headers = {}
        if allowance:
            allowance.count()
            result["usage"] = allowance.info()
            headers["Set-Cookie"] = allowance.cookie()
        send_json(self, result, headers=headers)
