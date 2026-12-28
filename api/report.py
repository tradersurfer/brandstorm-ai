"""POST /api/report — the Full Report deep screen for one name.

Body: {"action": "run" | "status", "name": "...", "classes": ["009"],
       "states": ["DC"], "region": "...", "account": {"session": "..."}}

- status: how many Full Report credits and free re-runs this device's login has.
- run: spends one credit (or the one free re-run of the same name within
  7 days) and returns the report. A credit is spent only when the report
  finishes, so a failed run costs nothing.

A credit comes from one paid Full Report checkout (Stripe webhook). Nothing
about the name is stored except a hash, used only for the free re-run.
Preview deployments can set REPORT_PREVIEW_OPEN=1 to test without a credit;
that switch is ignored on production.
"""

from http.server import BaseHTTPRequestHandler
import os

try:
    from api._common import as_list, rate_limited, read_json, send_json
    from api import _entitle as E
    from api import _quota as Q
except ImportError:  # Vercel may load the file as a top-level module
    from _common import as_list, rate_limited, read_json, send_json
    import _entitle as E
    import _quota as Q


def preview_open(env=os.environ) -> bool:
    return str(env.get("REPORT_PREVIEW_OPEN", "")).strip() == "1" and env.get("VERCEL_ENV") != "production"


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # never log request lines with names
        pass

    def do_GET(self):
        send_json(self, {"error": "POST a JSON body"}, 405)

    def do_POST(self):
        if rate_limited(self, limit=6):
            return send_json(self, {"error": "Too many tries. Wait a minute and try again."}, 429)
        try:
            body = read_json(self)
        except Exception as e:
            return send_json(self, {"error": f"bad request: {e}"}, 400)
        action = str(body.get("action") or "run")
        session = str(Q.account_from(body).get("session") or "")
        is_open = preview_open()
        store = h = None
        if not is_open:
            if not E.configured():
                return send_json(self, {"error": "Full Reports aren't switched on yet."}, 503)
            try:
                store = E.Store(os.environ["BLOB_READ_WRITE_TOKEN"])
                h = E.session_hash(store, session)
            except Exception as exc:
                print("report store error:", type(exc).__name__)
                return send_json(self, {"error": "Couldn't check your reports right now. Try again shortly."}, 502)
            if not h:
                return send_json(self, {"error": "Log in to use your Full Report.", "login": True}, 401)
        if action == "status":
            status = {"credits_left": 1, "reruns_left": 0, "bought": 0, "preview": True} if is_open \
                else E.report_status(store, h)
            return send_json(self, status)
        name = str(body.get("name") or "").strip()
        if not name or len(name) > 80:
            return send_json(self, {"error": "name is required (80 characters max)"}, 400)
        pick = None
        if not is_open:
            pick = E.pick_report_credit(store, h, name)
            if not pick:
                return send_json(self, {"error": "You have no Full Report left. Buy one to screen this name.",
                                        "buy": True}, 402)
        from brandstorm.deep.report import run_full_report
        try:
            result = run_full_report(
                name,
                classes=[c.zfill(3) for c in as_list(body.get("classes"), 6) if c.isdigit()],
                states=[s.upper() for s in as_list(body.get("states"), 8)],
                region=(str(body.get("region") or "").strip() or None),
            )
        except Exception as e:  # report, never fake a clear; the credit is kept
            return send_json(self, {"error": f"report failed, your credit wasn't used: {type(e).__name__}: {e}"}, 500)
        if pick:
            try:
                E.spend_report_credit(store, h, pick[0], pick[1], name)
            except Exception as exc:  # the buyer still gets the report they paid for
                print("report credit error:", type(exc).__name__)
            result["credit"] = {"kind": pick[1], **E.report_status(store, h)}
        else:
            result["credit"] = {"kind": "preview"}
        send_json(self, result)
