"""Full Report credits: one paid checkout = one report, spent only on success."""
import time
from unittest import mock

from api import _entitle as E
from tests.test_checkout_login import CS, ENV, LIVE, _call

H = E.email_hash("pay@x.com")


def paid_report_store(created=1000):
    s = E.MemoryStore()
    E.apply_event(s, {"type": "checkout.session.completed", "created": created, "data": {"object": {
        "id": CS, "mode": "payment", "payment_status": "paid", "customer_details": {"email": "Pay@X.com"}}}}, ENV)
    return s


def test_paid_report_checkout_adds_exactly_one_credit():
    s = paid_report_store()
    assert E.report_status(s, H, now=1001) == {"credits_left": 1, "reruns_left": 0, "bought": 1}
    # Stripe re-sends the same event: still one credit.
    E.apply_event(s, {"type": "checkout.session.completed", "created": 1000, "data": {"object": {
        "id": CS, "mode": "payment", "payment_status": "paid", "customer_details": {"email": "pay@x.com"}}}}, ENV)
    assert E.report_status(s, H)["bought"] == 1


def test_subscription_checkout_adds_no_report_credit():
    s = E.MemoryStore()
    E.apply_event(s, {"type": "checkout.session.completed", "created": 1, "data": {"object": {
        "id": CS, "mode": "subscription", "payment_status": "paid", "customer_details": {"email": "pay@x.com"}}}}, ENV)
    assert E.report_status(s, H)["bought"] == 0


def test_credit_rerun_rules():
    s = paid_report_store()
    cid, kind = E.pick_report_credit(s, H, "Brightloom", now=2000)
    assert kind == "new"
    E.spend_report_credit(s, H, cid, kind, "Brightloom", now=2000)
    assert E.pick_report_credit(s, H, "Other Name", now=2001) is None      # no credit left
    assert E.pick_report_credit(s, H, "Bright Loom", now=2001)[1] == "rerun"  # same name, squashed
    E.spend_report_credit(s, H, cid, "rerun", "Brightloom", now=2002)
    assert E.pick_report_credit(s, H, "Brightloom", now=2003) is None      # one re-run only
    s2 = paid_report_store()
    cid, _ = E.pick_report_credit(s2, H, "Brightloom", now=2000)
    E.spend_report_credit(s2, H, cid, "new", "Brightloom", now=2000)
    assert E.pick_report_credit(s2, H, "Brightloom", now=2000 + 8 * 86400) is None  # re-run window over


def test_stored_credit_never_holds_the_name():
    s = paid_report_store()
    cid, kind = E.pick_report_credit(s, H, "Brightloom", now=2000)
    E.spend_report_credit(s, H, cid, kind, "Brightloom", now=2000)
    assert "brightloom" not in str(s.data).lower()


def _logged_in(s):
    session = "S" * 40
    s.put(E._tok_path("session", session), {"h": H, "exp": int(time.time() + 3600)})
    return session


FAKE = {"name": "Brightloom", "verdict": {"level": "yellow"}}


def test_report_endpoint_needs_login_and_credit(monkeypatch):
    s = paid_report_store()
    monkeypatch.delenv("REPORT_PREVIEW_OPEN", raising=False)
    code, d = _call("api.report", {"action": "status"}, monkeypatch, s, {**LIVE, **ENV})
    assert code == 401 and d.get("login")
    session = _logged_in(s)
    code, d = _call("api.report", {"action": "status", "account": {"session": session}}, monkeypatch, s, {**LIVE, **ENV})
    assert code == 200 and d["credits_left"] == 1
    with mock.patch("brandstorm.deep.report.run_full_report", lambda *a, **k: dict(FAKE)):
        code, d = _call("api.report", {"action": "run", "name": "Brightloom", "account": {"session": session}},
                        monkeypatch, s, {**LIVE, **ENV})
        assert code == 200 and d["credit"]["kind"] == "new" and d["credit"]["credits_left"] == 0
        code, d = _call("api.report", {"action": "run", "name": "Other", "account": {"session": session}},
                        monkeypatch, s, {**LIVE, **ENV})
        assert code == 402 and d.get("buy")


def test_failed_report_keeps_the_credit(monkeypatch):
    s = paid_report_store()
    session = _logged_in(s)

    def boom(*a, **k):
        raise RuntimeError("source down")
    with mock.patch("brandstorm.deep.report.run_full_report", boom):
        code, d = _call("api.report", {"action": "run", "name": "Brightloom", "account": {"session": session}},
                        monkeypatch, s, {**LIVE, **ENV})
    assert code == 500 and "wasn't used" in d["error"]
    assert E.report_status(s, H)["credits_left"] == 1


def test_preview_switch_is_ignored_on_production(monkeypatch):
    from api import report as R
    assert R.preview_open({"REPORT_PREVIEW_OPEN": "1", "VERCEL_ENV": "preview"})
    assert not R.preview_open({"REPORT_PREVIEW_OPEN": "1", "VERCEL_ENV": "production"})
    assert not R.preview_open({})


def test_report_page_built_routed_and_not_for_sale():
    import json, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    v = json.load(open(os.path.join(root, "vercel.json")))
    assert {"source": "/report", "destination": "/web/pages/report.html"} in v["rewrites"]
    assert v["functions"]["api/report.py"]["maxDuration"] >= 60
    page = open(os.path.join(root, "web/pages/report.html")).read()
    assert "/web/report.js" in page and "frForm" in page
    plan = open(os.path.join(root, "web/pages/plans-full-report.html")).read()
    assert "Coming soon" in plan and "buy.stripe.com" not in plan


def test_report_form_really_hides_when_logged_out():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    css = open(os.path.join(root, "web/site.css")).read()
    assert ".fr-form[hidden]" in css  # .fr-form sets display:grid, which beats the hidden attribute


def test_free_code_checkout_adds_a_credit():
    s = E.MemoryStore()
    E.apply_event(s, {"type": "checkout.session.completed", "created": 5, "data": {"object": {
        "id": CS, "mode": "payment", "payment_status": "no_payment_required",
        "customer_details": {"email": "pay@x.com"}}}}, ENV)
    assert E.report_status(s, H)["credits_left"] == 1
    s2 = E.MemoryStore()
    E.apply_event(s2, {"type": "checkout.session.completed", "created": 5, "data": {"object": {
        "id": CS, "mode": "payment", "payment_status": "unpaid", "customer_details": {"email": "pay@x.com"}}}}, ENV)
    assert E.report_status(s2, H)["bought"] == 0


def test_report_buy_buttons_wired_but_hidden_until_link_set():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for f in ("web/pages/pricing.html", "web/pages/plans-full-report.html"):
        page = open(os.path.join(root, f)).read()
        assert 'data-plan="report"' in page and '<a class="buy' in page and "buy.stripe.com" not in page
    js = open(os.path.join(root, "web/site.js")).read()
    assert "data-soon" in js and "data-sale" in js
