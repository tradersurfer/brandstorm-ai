"""Secure log in: straight back from Stripe checkout, log out, and no unlock by email alone."""
import io, json, time

from api import _entitle as E
from api._common import rate_limited as _common_rate_limited

ENV = {"STRIPE_PRODUCT_STARTER": "prod_Starter1", "STRIPE_PRODUCT_PRO": "prod_Pro1"}
LIVE = {"BLOB_READ_WRITE_TOKEN": "vercel_blob_rw_x_y", "STRIPE_WEBHOOK_SECRET": "whsec_x"}
CS = "cs_live_a1B2c3D4e5F6g7H8i9J0kLmNoPqRsTuVwXyZ"


def checkout_store(interval="year", cs=CS, created=1000):
    """The events a yearly (or monthly) Payment Link checkout sends, in a racy order."""
    s = E.MemoryStore()
    E.apply_event(s, {"type": "checkout.session.completed", "created": created, "data": {"object": {
        "id": cs, "mode": "subscription", "customer": "cus_ABC123", "payment_status": "paid",
        "customer_details": {"email": "Pay@X.com"}}}}, ENV)
    E.apply_event(s, {"type": "customer.subscription.created", "created": created, "data": {"object": {
        "id": "sub_ABC123", "customer": "cus_ABC123", "status": "active",
        "items": {"data": [{"price": {"product": "prod_Starter1", "recurring": {"interval": interval}}}]}}}}, ENV)
    return s


def test_yearly_checkout_switches_starter_on_like_monthly():
    for interval in ("year", "month"):
        assert E.plan_for(checkout_store(interval), "pay@x.com") == "starter"


def test_checkout_return_logs_one_device_in_once():
    s = checkout_store()
    plan, session = E.finish_checkout(s, CS, now=1100)
    assert plan == "starter" and E.session_plan(s, session, now=1200) == "starter"
    assert E.finish_checkout(s, CS, now=1101) is None              # single use


def test_checkout_return_waits_for_the_webhook_then_expires():
    assert E.finish_checkout(E.MemoryStore(), CS, now=1) == "pending"
    s = checkout_store(created=1000)
    assert E.finish_checkout(s, CS, now=1000 + E.CHECKOUT_TTL + 1) is None


def test_resent_event_does_not_reopen_a_used_checkout():
    s = checkout_store()
    E.finish_checkout(s, CS, now=1100)
    E.apply_event(s, {"type": "checkout.session.completed", "created": 1200, "data": {"object": {
        "id": CS, "customer": "cus_ABC123", "customer_details": {"email": "pay@x.com"}}}}, ENV)
    assert E.finish_checkout(s, CS, now=1300) is None


def test_bad_session_ids_are_refused_and_ids_are_stored_hashed():
    s = checkout_store()
    for bad in ("", "cs_live_", "sub_123", "cs_live_" + "x" * 300, CS + "/../x"):
        assert E.finish_checkout(s, bad, now=1100) is None
    assert CS not in json.dumps(s.data) and "pay@x.com" not in json.dumps(s.data).lower()


def test_logout_ends_the_session():
    s = checkout_store()
    _, session = E.finish_checkout(s, CS, now=1100)
    assert E.end_session(s, session, now=1200)
    assert E.session_plan(s, session, now=1201) is None


def test_email_alone_unlock_is_off_by_default():
    assert not E.email_unlock_on(LIVE)
    assert not E.email_unlock_on({"UNLOCK_BY_EMAIL": "1"})          # records not configured
    assert E.email_unlock_on({**LIVE, "UNLOCK_BY_EMAIL": "1"})


def _call(mod, body, monkeypatch, store, env, real_limit=False):
    import importlib
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(E, "Store", lambda token: store)
    m = importlib.import_module(mod)
    m.rate_limited = _common_rate_limited if real_limit else (lambda *a, **k: False)
    raw = json.dumps(body).encode()
    h = m.handler.__new__(m.handler)
    h.headers = {"Content-Length": str(len(raw))}
    h.rfile, h.wfile = io.BytesIO(raw), io.BytesIO()
    sent = {}
    def send_response(code): sent["code"] = code
    h.send_response, h.send_header, h.end_headers = send_response, lambda *a: None, lambda: None
    h.do_POST()
    out = h.wfile.getvalue().decode()
    return sent.get("code"), json.loads(out[out.index("{"):]) if "{" in out else {}


def test_unlock_endpoint_refuses_email_alone(monkeypatch):
    s = checkout_store()
    monkeypatch.delenv("UNLOCK_BY_EMAIL", raising=False)
    code, d = _call("api.unlock", {"email": "pay@x.com"}, monkeypatch, s, {**LIVE, **ENV})
    assert code == 403 and d.get("login") and "plan" not in d


def test_login_endpoint_checkout_works_without_an_email_key(monkeypatch):
    s = checkout_store(created=time.time())
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    code, d = _call("api.login", {"action": "checkout", "session_id": CS}, monkeypatch, s, {**LIVE, **ENV})
    assert code == 200 and d["plan"] == "starter" and d["session"]
    code, d = _call("api.login", {"action": "start", "email": "pay@x.com"}, monkeypatch, s, {**LIVE, **ENV})
    assert code == 503 and d.get("coming_soon")


def test_checkout_polling_is_not_cut_off_by_the_email_rate_limit(monkeypatch):
    from api import _common
    _common._hits.clear()
    s = E.MemoryStore()
    codes = [_call("api.login", {"action": "checkout", "session_id": CS}, monkeypatch, s, {**LIVE, **ENV}, real_limit=True)[0] for _ in range(12)]
    assert codes.count(404) == 12            # still waiting on Stripe, never "too many tries"
    _common._hits.clear()
    starts = [_call("api.login", {"action": "start", "email": "a@b.co"}, monkeypatch, s, {**LIVE, **ENV, "RESEND_API_KEY": "re_x"}, real_limit=True)[0] for _ in range(8)]
    assert 429 in starts                     # emailing links stays tight
    _common._hits.clear()
