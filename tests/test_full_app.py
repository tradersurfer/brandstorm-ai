"""Settings, filters, search and reference pages: everything shown does something and says what is true."""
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
import content as C  # noqa: E402
from brandstorm.clearance.registries import REGISTRIES  # noqa: E402
from brandstorm.clearance.state_open import DATASETS  # noqa: E402


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


JS = {n: read("web/" + n) for n in os.listdir(os.path.join(ROOT, "web")) if n.endswith(".js")}
ROUTES = {r["source"]: r["destination"] for r in json.loads(read("vercel.json"))["rewrites"]}


def test_every_built_page_has_a_route():
    for path, dest in B.routes():
        assert ROUTES.get(path) == dest, path


def test_data_files_are_built_and_the_app_ships_the_same_words():
    for rel, text in B.data_files().items():
        assert read(rel) == text, "Run python3 scripts/build_pages.py: " + rel
    assert read("web/content.json") == read(B.NATIVE_CONTENT)


def test_classes_and_industries():
    assert [c for c, _, _ in C.CLASSES] == ["%03d" % i for i in range(1, 46)]
    in_results = dict(re.findall(r"'(\d{3})': '([^']*)'", JS["results.js"]))
    assert in_results == C.CLASS_NAME
    keys = [tuple(sorted(cs)) for _, _, cs, _ in C.INDUSTRIES]
    assert len(set(keys)) == len(keys)  # a saved report finds its industry again by its classes
    for i, _, cs, _ in C.INDUSTRIES:
        assert 1 <= len(cs) <= 6 and all(c in C.CLASS_NAME for c in cs), i  # /api/check reads six at most


def test_states_page_only_claims_a_check_where_the_engine_makes_one():
    st = C.states()
    assert {s["code"] for s in st} == set(REGISTRIES) and len(st) == 51
    assert {s["code"] for s in st if s["live"]} == set(DATASETS) == set(C.STATE_LIMITS)
    html = read("web/pages/states.html")
    assert html.count('class="pill live"') == len(DATASETS)


def test_every_setting_is_read_somewhere():
    html = read("web/pages/settings.html")
    prefs = set(re.findall(r'data-pref="(\w+)"', html))
    assert prefs == {"industry", "social", "warn", "keep", "text", "haptics"}
    others = "".join(v for k, v in JS.items() if k != "settings.js") + read("scripts/build_pages.py")
    for p in prefs:
        assert re.search(r"(prefs\(\)|prefs\.get\(\)|\|\|\{\}\))\.%s" % p, others), p
    for w in ("library", "rejected"):
        assert 'data-wipe="%s"' % w in html


def test_menu_items_are_real_pages_and_policies_moved_to_settings():
    app = JS["app.js"]
    drawer = re.findall(r"\['(/[^']*)', '[^']*', I\.\w+, '", app[app.index("const DRAWER"):app.index("const path =")])
    assert len(drawer) == 7
    for h in drawer:
        assert h in ROUTES, h
    settings = read("web/pages/settings.html")
    for h in ("/terms", "/privacy", "/refunds", "/about", "/how-it-works", "/restore"):
        assert 'href="%s"' % h in settings


def test_search_never_sends_or_shows_what_you_type():
    js = JS["search.js"]
    assert re.findall(r"fetch\(([^)]*)\)", js) == ["'/web/content.json'"]
    assert "location.search" not in js and "?q=" not in js


def test_sample_is_marked_as_made_up():
    assert "made-up example" in C.SAMPLE["disclaimer"]
    assert all(not m["serial"] for m in C.SAMPLE["uspto"]["matches"])
    assert "invented" in read("web/pages/sample-report.html")


def test_guides_name_their_sources_and_stay_plain():
    for g in C.GUIDES:
        assert g["sources"] and all(u.startswith("https://www.uspto.gov/") or "sba.gov/" in u for _, u in g["sources"]), g["slug"]
        for _, path in g["links"]:
            assert path == "/" or path in ROUTES, path
        text = json.dumps(g, ensure_ascii=False)
        assert "—" not in text and "<" not in text


def test_the_reason_to_buy_is_unchanged():
    lib = JS["library.js"]
    assert "Saving to your Library and PDF reports come with Starter or Pro. Starter has 2 brand projects and Pro has 5. " in lib
    assert "const FREE_MAX = 10;" in JS["rejected.js"] and "const PAID_MAX = 200;" in JS["rejected.js"]
    q = read("api/_quota.py")
    assert "FREE_LIMIT = 20" in q and "STARTER_LIMIT = 50" in q


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_report_shows_partly_checked_and_skipped_honestly():
    code = """
      global.window = {}; const fs = require('fs'); eval(fs.readFileSync('web/data.js','utf8')); eval(fs.readFileSync('web/results.js','utf8'));
      const s = JSON.parse(fs.readFileSync('web/content.json','utf8')).sample;
      const a = window.BrandStormResults.sheet(s); s.social = {status:'skipped'}; const b = window.BrandStormResults.sheet(s);
      console.log(JSON.stringify({a, b}));"""
    out = json.loads(subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    assert "For: Restaurants and catering" in out["a"] and "Partly checked" in out["a"]
    assert "Couldn&#39;t check automatically: business registries in NC, Google Play and the web." in out["a"]
    assert "Turned off" in out["b"] and "social handles, " not in out["b"].split("What to do next")[0].split("check automatically")[1]
