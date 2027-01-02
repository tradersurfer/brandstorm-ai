"""NameSift's own web address: pages move, the first address keeps working for the app and Stripe."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_pages as B  # noqa: E402

NEW, OLD = "https://namesift.jecigroup.co", "https://brandstorm.jecigroup.co"
node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


CONF = json.loads(read("vercel.json"))
MOVE = CONF["redirects"][0]
PHONE = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Mobile Safari/537.36"


def goes_to(path, agent=PHONE, host="brandstorm.jecigroup.co"):
    """Where the first redirect sends a request, or None. Vercel matches whole values."""
    if host != MOVE["has"][0]["value"] or re.fullmatch(MOVE["missing"][0]["value"], agent):
        return None
    m = re.fullmatch(MOVE["source"], path)
    return MOVE["destination"].replace("$1", m.group(1)) if m else None


def test_old_pages_open_at_the_new_address():
    for path in ["/"] + [r[0] for r in B.routes()] + ["/unlock"]:
        assert goes_to(path) == NEW + path, path
        assert goes_to(path, host="namesift.jecigroup.co") is None  # no loop


def test_old_address_still_answers_the_app_and_stripe():
    apis = ["/api/" + f[:-3] for f in os.listdir(os.path.join(ROOT, "api")) if f.endswith(".py") and not f.startswith("_")]
    assert "/api/stripe_webhook" in apis and "/api/check" in apis
    for path in apis + ["/download/NameSift.apk", "/download/BrandStorm.apk", "/web/site.js", "/assets/namesift-og.png", "/sw.js", "/move", "/.well-known/assetlinks.json"]:
        assert goes_to(path) is None, path
        assert goes_to(path, agent="Stripe/1.0 (+https://stripe.com/docs/webhooks)") is None, path


def test_older_phone_apps_stay_where_they_are():
    # They show the site inside the app; another host would open the browser instead.
    for agent in (PHONE + " NameSiftApp/0.3 BrandStormApp/0.3", PHONE + " BrandStormApp/0.2", PHONE.replace("; K)", "; K; wv)")):
        assert goes_to("/library", agent=agent) is None


def test_redirect_can_be_taken_back():
    assert MOVE["permanent"] is False  # browsers remember permanent ones


def test_only_the_new_address_is_shown():
    for rel, html in B.build().items():
        assert "brandstorm.jecigroup.co" not in html, rel
        assert html.index("/web/move.js") < html.index("/web/site.js"), rel  # before login.js tidies the address
    for rel in ("api/login.py", "web/app.js", "web/waitlist.js"):
        assert OLD not in read(rel) and NEW[8:] in read(rel), rel


def test_move_page_talks_to_the_new_address_only():
    html = read("web/move.html")
    assert "postMessage({ type: 'namesift-move', saved: saved }, NEW)" in html and '"*"' not in html and "'*'" not in html
    head = next(h for h in CONF["headers"] if h["source"] == "/move")
    assert {"key": "Content-Security-Policy", "value": "frame-ancestors " + NEW} in head["headers"]


# Two browser windows at two addresses, each with its own storage, passing messages by the browser's rules.
HARNESS = r"""
const fs = require('fs'), vm = require('vm');
const [NEW, OLD] = ['https://namesift.jecigroup.co', 'https://brandstorm.jecigroup.co'];
const input = JSON.parse(process.argv[1]);
function store(seed, full) { const m = new Map(Object.entries(seed)); return { getItem: k => m.has(k) ? m.get(k) : null, setItem: (k, v) => { if (full) throw new Error('full'); m.set(k, String(v)); }, removeItem: k => m.delete(k), all: () => Object.fromEntries(m) }; }
function win(origin, path, ls) {
  const u = new URL(origin + path), on = [];
  const w = { origin, on, location: { origin, pathname: u.pathname, search: u.search, reload() { w.reloaded = true; } }, localStorage: ls,
    addEventListener: (t, f) => { if (t === 'message') on.push(f); else f(); }, removeEventListener: (t, f) => { const i = on.indexOf(f); if (i >= 0) on.splice(i, 1); } };
  w.window = w; w.setTimeout = (f, ms) => { if (ms < 1000) setTimeout(f, 20); return 0; }; w.clearTimeout = () => {};
  w.from = src => ({ postMessage: (data, target) => { if (target === origin) setTimeout(() => on.slice().forEach(f => f({ origin: src.origin, source: w.as, data: JSON.parse(JSON.stringify(data)) })), 0); } });
  return w;
}
const oldLS = store(input.old), newLS = store(input.here, input.full);
const page = win(NEW, input.path, newLS); page.opened = 0;
page.document = { readyState: 'complete', createElement: () => ({ setAttribute() {}, remove() {} }), body: { appendChild(f) {
  page.opened++;
  if (input.offline) return;
  const child = win(input.stranger ? 'https://example.com' : OLD, '/move', oldLS);
  f.contentWindow = child.from(page); page.as = f.contentWindow;      // what the new page sees as the frame
  child.parent = page.from(child); child.as = child.parent;           // what the frame sees as its parent
  vm.runInNewContext(fs.readFileSync('web/move.html', 'utf8').match(/<script>([\s\S]*)<\/script>/)[1], child);
} } };
vm.runInNewContext(fs.readFileSync('web/move.js', 'utf8'), page);
setTimeout(() => console.log(JSON.stringify({ old: oldLS.all(), here: newLS.all(), opened: page.opened, reloaded: !!page.reloaded })), 150);
"""
LIB, REJ, PLAN, SET, DONE = "brandstorm.library.v1", "brandstorm.rejected.v1", "brandstorm.plan.v1", "namesift.settings.v1", "namesift.moved.v1"


def visit(old=None, here=None, path="/library", **more):
    dump = lambda d: {k: v if isinstance(v, str) else json.dumps(v) for k, v in (d or {}).items()}  # noqa: E731
    arg = json.dumps(dict(old=dump(old), here=dump(here), path=path, **more))
    out = json.loads(subprocess.run(["node", "-e", HARNESS, arg], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    for side in ("old", "here"):
        out[side] = {k: v if k == DONE else json.loads(v) for k, v in out[side].items()}
    return out


def item(name, day="2026-12-28T10:00:00Z", **kw):
    return dict(id=name, name=name, checked_at=day, **kw)


SAVED = {
    LIB: {"items": [item("Quillmoor", project="p1")], "projects": [{"id": "p1", "name": "Shop"}]},
    REJ: [dict(key="brandly", name="Brandly", checked_at="2026-12-28T10:00:00Z")],
    PLAN: {"plan": "pro", "features": ["library"], "session": "s" * 40},
    SET: {"industry": "retail"},
}


@node
def test_saved_names_and_the_plan_move_on_the_first_visit():
    out = visit(SAVED)
    assert {k: out["here"][k] for k in SAVED} == SAVED and out["here"][DONE]
    assert out["old"] == {} and out["reloaded"]


@node
def test_it_happens_once():
    out = visit(SAVED, here={DONE: "2027-01-02"})
    assert out["opened"] == 0 and out["old"] == SAVED


@node
def test_nothing_already_here_is_lost():
    here = {
        LIB: {"items": [item("Northfield"), item("Quillmoor", project="")], "projects": []},
        REJ: [dict(key="brandly", name="Brandly", checked_at="2027-01-02T10:00:00Z")],
        PLAN: {"plan": "starter", "session": "n" * 40},
        SET: {"industry": "food"},
    }
    out = visit(SAVED, here=here)["here"]
    assert [i["name"] for i in out[LIB]["items"]] == ["Northfield", "Quillmoor"]
    assert out[LIB]["projects"] == SAVED[LIB]["projects"]
    assert out[REJ] == here[REJ] and out[PLAN] == here[PLAN] and out[SET] == here[SET]


@node
def test_failures_leave_the_old_copy_and_try_again():
    for why in ({"offline": True}, {"full": True}, {"stranger": True}):
        out = visit(SAVED, **why)
        assert out["old"] == SAVED and DONE not in out["here"] and not out["reloaded"], why


@node
def test_checkout_return_is_left_alone():
    out = visit(SAVED, path="/login?checkout=cs_live_abc")
    assert out["opened"] == 0 and out["old"] == SAVED


@node
def test_first_time_visitor():
    out = visit()
    assert list(out["here"]) == [DONE] and not out["reloaded"]
