import json

from api import _entitle as E

ENV = {"STRIPE_PRODUCT_STARTER": "prod_Starter1", "STRIPE_PRODUCT_PRO": "prod_Pro1"}
LIVE = {"BLOB_READ_WRITE_TOKEN": "vercel_blob_rw_x_y", "STRIPE_WEBHOOK_SECRET": "whsec_x"}


def paid_store(email="pay@x.com"):
    s = E.MemoryStore()
    E.apply_event(s, {"type": "customer.created", "data": {"object": {"id": "cus_ABC123", "email": email}}}, ENV)
    E.apply_event(s, {"type": "customer.subscription.created", "created": 1, "data": {"object": {
        "id": "sub_ABC123", "customer": "cus_ABC123", "status": "active",
        "items": {"data": [{"price": {"product": "prod_Starter1"}}]}}}}, ENV)
    return s


def test_login_is_off_until_a_resend_key_is_set():
    assert not E.login_on(LIVE)
    assert not E.login_on({"RESEND_API_KEY": "re_abc"})  # plan records not configured
    assert E.login_on({**LIVE, "RESEND_API_KEY": "re_abc"})


def test_no_link_for_an_email_without_a_plan():
    assert E.start_login(E.MemoryStore(), "nobody@x.com") is None


def test_link_works_once_then_device_session_keeps_the_plan():
    s = paid_store()
    token = E.start_login(s, "PAY@x.com", now=1000)
    assert token and len(token) >= 30
    plan, session = E.finish_login(s, token, now=1100)
    assert plan == "starter"
    assert E.finish_login(s, token, now=1101) is None          # single use
    assert E.session_plan(s, session, now=2000) == "starter"
    assert E.session_plan(s, session, now=1100 + E.SESSION_TTL + 1) is None


def test_link_expires_after_fifteen_minutes():
    s = paid_store()
    token = E.start_login(s, "pay@x.com", now=1000)
    assert E.finish_login(s, token, now=1000 + E.LINK_TTL + 1) is None


def test_bad_tokens_are_refused_and_tokens_are_stored_hashed():
    s = paid_store()
    token = E.start_login(s, "pay@x.com", now=1000)
    assert E.finish_login(s, "short", now=1001) is None
    assert E.finish_login(s, "x" * 43, now=1001) is None
    dump = json.dumps(s.data)
    assert token not in dump and "pay@x.com" not in dump


def test_session_follows_plan_changes():
    s = paid_store()
    _, session = E.finish_login(s, E.start_login(s, "pay@x.com", now=1), now=2)
    E.apply_event(s, {"type": "customer.subscription.deleted", "created": 5, "data": {"object": {
        "id": "sub_ABC123", "customer": "cus_ABC123", "status": "canceled",
        "items": {"data": [{"price": {"product": "prod_Starter1"}}]}}}}, ENV)
    assert E.session_plan(s, session, now=10) == "none"


def test_login_email_has_the_link_and_no_other_address():
    msg = E.login_email("pay@x.com", "https://brandstorm.jecigroup.co/login?token=abc")
    assert "https://brandstorm.jecigroup.co/login?token=abc" in msg["text"]
    assert msg["html"].count("https://") == 1
    assert "15 minutes" in msg["text"]


def test_login_page_and_routes():
    v = json.load(open("vercel.json"))
    assert {"source": "/login", "destination": "/web/pages/login.html"} in v["rewrites"]
    assert any(r["source"] == "/unlock" and r["destination"] == "/login" for r in v["redirects"])
    assert "api/login.py" in v["functions"]
    html = open("web/pages/login.html").read()
    assert 'id="loginForm"' in html and "/web/login.js" in html and "#" not in html.split("<main>")[1].split("</main>")[0].replace("&#", "")
    menu = open("web/index.html").read()
    assert '<a href="/login">Log in</a>' in menu
