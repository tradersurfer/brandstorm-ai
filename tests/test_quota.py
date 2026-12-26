import io, json, time

from api import _entitle as E
from api import _quota as Q

KEY = "k" * 64
# The old "payment email alone" unlock, now off unless the owner opts back in.
LEGACY = {"UNLOCK_BY_EMAIL": "1", "BLOB_READ_WRITE_TOKEN": "vercel_blob_rw_x_y", "STRIPE_WEBHOOK_SECRET": "whsec_x"}
JAN = time.mktime((2027, 1, 15, 12, 0, 0, 0, 0, 0))
FEB = time.mktime((2027, 2, 1, 12, 0, 0, 0, 0, 0))


def cookie_val(a):
    return a.cookie().split(";", 1)[0].split("=", 1)[1]


def run(n, cookie="", account=None, env=None, now=JAN, lookup=None):
    a = None
    for _ in range(n):
        a = Q.Allowance(KEY, cookie, account or {}, env or {}, now=now, plan_lookup=lookup)
        if a.blocked:
            break
        a.count()
        cookie = cookie_val(a)
    return a, cookie


def test_free_browser_stops_at_20_then_resets_next_month():
    a, c = run(Q.FREE_LIMIT)
    assert a.used == 20
    b = Q.Allowance(KEY, c, {}, {}, now=JAN)
    assert b.blocked and b.info() == {"plan": "none", "used": 20, "limit": 20, "left": 0, "month": "2027-01"}
    assert "20 free checks" in Q.blocked_message(b)
    assert not Q.Allowance(KEY, c, {}, {}, now=FEB).blocked


def test_edited_or_foreign_cookie_starts_from_zero_not_from_its_claim():
    _, c = run(Q.FREE_LIMIT)
    raw, sig = c.rsplit(".", 1)
    assert Q.Allowance(KEY, raw + ".0000", {}, {}, now=JAN).used == 0
    assert Q.Allowance("other" * 13, c, {}, {}, now=JAN).used == 0
    forged = Q.pack("x", {"m": "2027-01", "n": 0, "p": "pro", "pt": int(JAN), "a": "e:abc"})
    assert Q.Allowance(KEY, forged, {}, {}, now=JAN).plan == "none"


def test_pro_has_no_cap_and_plan_is_cached_for_a_day():
    calls = []
    lookup = lambda acc, env: calls.append(1) or "pro"
    a, c = run(60, account={"email": "pro@b.co"}, env=LEGACY, lookup=lookup)
    assert a.plan == "pro" and not a.blocked and a.info()["left"] is None
    assert len(calls) == 1  # looked up once, then read from the signed cookie
    Q.Allowance(KEY, c, {"email": "pro@b.co"}, LEGACY, now=JAN + 2 * 86400, plan_lookup=lookup)
    assert len(calls) == 2  # rechecked after a day


def test_starter_stops_at_50_and_switching_email_rechecks():
    a, c = run(Q.STARTER_LIMIT + 1, account={"email": "st@b.co"}, env=LEGACY, lookup=lambda acc, env: "starter")
    assert a.blocked and a.limit == 50 and "Starter" in Q.blocked_message(a)
    b = Q.Allowance(KEY, c, {"email": "other@b.co"}, LEGACY, now=JAN, plan_lookup=lambda acc, env: "none")
    assert b.plan == "none" and b.blocked  # 51 > 20 on the free plan


def test_email_alone_is_ignored_by_default():
    env = {"BLOB_READ_WRITE_TOKEN": "vercel_blob_rw_x_y", "STRIPE_WEBHOOK_SECRET": "whsec_x"}
    a = Q.Allowance(KEY, "", {"email": "pro@b.co"}, env, now=JAN, plan_lookup=lambda acc, e: "pro")
    assert a.plan == "none" and a.limit == Q.FREE_LIMIT


def test_email_alone_is_ignored_once_login_is_on():
    env = {"RESEND_API_KEY": "re_x", "BLOB_READ_WRITE_TOKEN": "vercel_blob_rw_x_y", "STRIPE_WEBHOOK_SECRET": "whsec_x"}
    a = Q.Allowance(KEY, "", {"email": "pro@b.co"}, env, now=JAN, plan_lookup=lambda acc, e: "pro")
    assert a.plan == "none" and a.limit == Q.FREE_LIMIT


def test_cookie_is_scoped_and_private():
    c = Q.Allowance(KEY, "", {}, {}, now=JAN).cookie()
    for part in ("Path=/api", "HttpOnly", "Secure", "SameSite=Lax"):
        assert part in c


def test_lookup_plan_uses_real_store_records(monkeypatch):
    s = E.MemoryStore()
    env = {"STRIPE_PRODUCT_PRO": "prod_Pro1", **LEGACY, "BLOB_READ_WRITE_TOKEN": "vercel_blob_rw_store_x"}
    E.apply_event(s, {"type": "customer.created", "data": {"object": {"id": "cus_ABC123", "email": "p@b.co"}}}, env)
    E.apply_event(s, {"type": "customer.subscription.created", "created": 1, "data": {"object": {
        "id": "sub_1", "customer": "cus_ABC123", "status": "trialing",
        "items": {"data": [{"price": {"product": "prod_Pro1"}}]}}}}, env)
    monkeypatch.setattr(E, "Store", lambda token: s)
    assert Q.lookup_plan({"email": "p@b.co"}, env) == "pro"
    token = E.start_login(s, "p@b.co")
    _, session = E.finish_login(s, token)
    assert Q.lookup_plan({"session": session}, env) == "pro"
    assert Q.lookup_plan({"email": "nobody@b.co"}, env) == "none"
    del env["UNLOCK_BY_EMAIL"]
    assert Q.lookup_plan({"email": "p@b.co"}, env) == "none"     # email alone no longer counts
    assert Q.lookup_plan({"session": session}, env) == "pro"


def test_no_secret_means_no_limit():
    class H: headers = {}
    assert Q.open_allowance(H(), {}, env={}) is None


def test_account_from_keeps_only_known_fields():
    assert Q.account_from({"account": {"email": "a@b.co", "x": "y"}}) == {"email": "a@b.co"}
    assert Q.account_from({"account": "nope"}) == {}


def test_check_endpoint_blocks_21st_free_check(monkeypatch):
    import api.check as C
    import brandstorm.check as BC
    monkeypatch.setattr(BC, "check_name", lambda name, **kw: {"name": name, "verdict": "x"})
    monkeypatch.setenv("BLOB_READ_WRITE_TOKEN", "vercel_blob_rw_store_secret")
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    cookie = ""
    statuses = []
    for i in range(21):
        h = C.handler.__new__(C.handler)
        body = json.dumps({"name": f"Name{i}"}).encode()
        h.headers = {"Content-Length": str(len(body)), "Cookie": f"bs_q={cookie}" if cookie else "",
                     "x-forwarded-for": f"10.0.0.{i}"}
        h.rfile, h.wfile = io.BytesIO(body), io.BytesIO()
        sent = {}
        h.send_response = lambda code, sent=sent: sent.__setitem__("code", code)
        h.send_header = lambda k, v, sent=sent: sent.__setitem__(k, v)
        h.end_headers = lambda: None
        h.do_POST()
        statuses.append(sent["code"])
        if "Set-Cookie" in sent:
            cookie = sent["Set-Cookie"].split(";", 1)[0].split("=", 1)[1]
        out = json.loads(h.wfile.getvalue())
    assert statuses[:20] == [200] * 20 and statuses[20] == 402
    assert out["limit_reached"] and out["usage"]["used"] == 20
