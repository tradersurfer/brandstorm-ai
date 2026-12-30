import hashlib, hmac, json, time

from api import _entitle as E

ENV = {"STRIPE_PRODUCT_STARTER": "prod_Starter1", "STRIPE_PRODUCT_PRO": "prod_Pro1"}


def sign(body: bytes, secret="whsec_test", t=None):
    t = int(time.time()) if t is None else t
    sig = hmac.new(secret.encode(), f"{t}.".encode() + body, hashlib.sha256).hexdigest()
    return f"t={t},v1={sig}"


def ev(etype, obj):
    return {"type": etype, "data": {"object": obj}}


def sub(status="active", prod="prod_Starter1", sid="sub_1", cus="cus_ABC123"):
    return {"id": sid, "customer": cus, "status": status, "current_period_end": 1900000000,
            "items": {"data": [{"price": {"product": prod}}]}}


def test_signature_good_bad_and_stale():
    body = b'{"x":1}'
    assert E.verify_signature(body, sign(body), "whsec_test")
    assert not E.verify_signature(body, sign(body, "whsec_other"), "whsec_test")
    assert not E.verify_signature(b'{"x":2}', sign(body), "whsec_test")
    assert not E.verify_signature(body, sign(body, t=int(time.time()) - 900), "whsec_test")
    assert not E.verify_signature(body, "", "whsec_test")


def test_subscription_flow_starter_then_pro_then_cancel():
    s = E.MemoryStore()
    assert E.plan_for(s, "a@b.co") == "none"
    E.apply_event(s, ev("customer.created", {"id": "cus_ABC123", "email": "A@B.co"}), ENV)
    E.apply_event(s, ev("customer.subscription.created", sub()), ENV)
    assert E.plan_for(s, "a@b.co") == "starter"
    E.apply_event(s, ev("customer.subscription.updated", sub(prod="prod_Pro1")), ENV)
    assert E.plan_for(s, "a@b.co") == "pro"
    E.apply_event(s, ev("customer.subscription.deleted", sub(prod="prod_Pro1")), ENV)
    assert E.plan_for(s, "a@b.co") == "none"


def test_subscription_before_customer_event_still_counts():
    s = E.MemoryStore()
    E.apply_event(s, ev("customer.subscription.created", sub(status="trialing")), ENV)
    E.apply_event(s, ev("checkout.session.completed", {"mode": "subscription", "customer": "cus_ABC123",
                                                        "customer_details": {"email": "x@y.io"}}), ENV)
    assert E.plan_for(s, "x@y.io") == "starter"


def test_unpaid_or_unknown_product_unlocks_nothing():
    s = E.MemoryStore()
    E.apply_event(s, ev("customer.created", {"id": "cus_ABC123", "email": "a@b.co"}), ENV)
    E.apply_event(s, ev("customer.subscription.created", sub(status="incomplete")), ENV)
    assert E.plan_for(s, "a@b.co") == "none"
    E.apply_event(s, ev("customer.subscription.updated", sub(prod="prod_Other")), ENV)
    assert E.plan_for(s, "a@b.co") == "none"


def test_one_time_report_without_customer():
    s = E.MemoryStore()
    E.apply_event(s, ev("checkout.session.completed", {"mode": "payment", "payment_status": "paid",
                                                        "customer": None, "customer_details": {"email": "r@p.com"}}), ENV)
    assert E.plan_for(s, "r@p.com") == "report"
    assert E.FEATURES["report"] == ["pdf"]


def test_emails_are_hashed_not_stored():
    s = E.MemoryStore()
    E.apply_event(s, ev("customer.created", {"id": "cus_ABC123", "email": "secret@corp.com"}), ENV)
    assert "secret@corp.com" not in json.dumps(s.data)


def test_bad_inputs_are_skipped():
    s = E.MemoryStore()
    assert E.apply_event(s, ev("customer.created", {"id": "nope", "email": "a@b.co"}), ENV) == "skipped"
    assert E.apply_event(s, ev("customer.created", {"id": "cus_ABC123", "email": "not-an-email"}), ENV) == "skipped"
    assert E.apply_event(s, ev("invoice.paid", {}), ENV) == "ignored"
    assert s.data == {}


def test_configured_needs_both_secrets():
    assert not E.configured({})
    assert not E.configured({"BLOB_READ_WRITE_TOKEN": "x", "STRIPE_WEBHOOK_SECRET": "nope"})
    assert E.configured({"BLOB_READ_WRITE_TOKEN": "x", "STRIPE_WEBHOOK_SECRET": "whsec_1"})


def test_store_id_from_token():
    assert E.Store("vercel_blob_rw_AbC123_secret").store_id == "AbC123"


def test_web_gates_only_when_live():
    lib = open("web/library.js").read()
    assert "let gating = true;" in lib  # no answer from the server never opens a paid feature
    assert "function canUse(feature)" in lib and "if (!gating) return true;" in lib
    html = _site()
    assert 'id="loginForm"' in html and "setGating(d.gating !== false)" in html


def _site():
    """All public pages plus the shared scripts, as one string."""
    import glob, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = [os.path.join(root, "web", "index.html")] + sorted(glob.glob(os.path.join(root, "web", "pages", "*.html"))) + sorted(glob.glob(os.path.join(root, "web", "*.js")))
    return "".join(open(f).read() for f in files)


class _LaggyStore(E.MemoryStore):
    """Reads see the state from before any pending writes (events running at the same moment)."""

    def __init__(self):
        super().__init__()
        self.pending = []

    def put(self, path, data):
        self.pending.append((path, data))

    def flush(self):
        for path, data in self.pending:
            E.MemoryStore.put(self, path, data)
        self.pending = []


def test_events_landing_at_the_same_moment_keep_the_subscription():
    # Dec 24 2026 bug: customer.updated read the customer record before the
    # subscription was saved, then wrote it back without the subscription.
    s = _LaggyStore()
    t = 1798086561
    events = [
        ev("customer.created", {"id": "cus_ABC123", "email": "m@x.com"}),
        ev("customer.subscription.created", sub()),
        ev("customer.updated", {"id": "cus_ABC123", "email": "m@x.com"}),
        ev("checkout.session.completed", {"mode": "subscription", "customer": "cus_ABC123",
                                          "customer_details": {"email": "m@x.com"}}),
    ]
    for e in events:  # every event reads before any of them writes
        e["created"] = t
        E.apply_event(s, e, ENV)
    s.flush()
    assert E.plan_for(s, "M@x.com") == "starter"


def test_older_subscription_event_arriving_late_is_ignored():
    s = E.MemoryStore()
    E.apply_event(s, ev("customer.created", {"id": "cus_ABC123", "email": "a@b.co"}), ENV)
    new = ev("customer.subscription.updated", sub(status="active")); new["created"] = 200
    old = ev("customer.subscription.created", sub(status="incomplete")); old["created"] = 100
    E.apply_event(s, new, ENV)
    assert E.apply_event(s, old, ENV) == "stale"
    assert E.plan_for(s, "a@b.co") == "starter"


def test_legacy_records_with_subs_still_unlock():
    s = E.MemoryStore()
    s.put(f"email/{E.email_hash('old@x.com')}.json", {"customers": ["cus_OLD123"], "report": False})
    s.put("cust/cus_OLD123.json", {"email": E.email_hash("old@x.com"),
                                   "subs": {"sub_OLD123": {"plan": "pro", "status": "active", "end": 1}}})
    assert E.plan_for(s, "old@x.com") == "pro"


def test_stripe_fallback_finds_a_plan_the_webhook_missed_and_saves_it():
    s = E.MemoryStore()
    calls = []

    def fetch(path, params):
        calls.append(path)
        if path == "customers":
            return {"data": [{"id": "cus_ABC123", "email": "m@x.com"}] if params["email"] == "m@x.com" else []}
        return {"data": [sub(sid="sub_Live123")]}

    assert E.plan_for(s, "M@x.com") == "none"
    assert E.stripe_lookup(s, "M@x.com", "rk_live_x", ENV, fetch) == "starter"
    assert E.plan_for(s, "m@x.com") == "starter"  # saved, no Stripe call needed next time
    assert "subscriptions" in calls


def test_stripe_fallback_with_no_customer_stays_none():
    s = E.MemoryStore()
    assert E.stripe_lookup(s, "nobody@x.com", "rk_live_x", ENV, lambda p, q: {"data": []}) == "none"


def test_read_key_only_accepts_restricted_keys():
    assert E.read_key({"STRIPE_READ_KEY": "rk_live_abc"}) == "rk_live_abc"
    assert E.read_key({"STRIPE_READ_KEY": "sk_live_abc"}) == ""
    assert E.read_key({}) == ""
