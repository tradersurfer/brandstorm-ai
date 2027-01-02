"""Plan prices and limits set Dec 30 2026: one set of numbers everywhere."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from api import _entitle as E

ROOT = Path(__file__).resolve().parent.parent


def read(p):
    return (ROOT / p).read_text(encoding="utf-8")


def test_yearly_is_ten_months():
    for m, y in ((7.99, 79.90), (14.99, 149.90)):
        assert round(m * 10, 2) == y


def test_pages_and_app_show_the_same_prices():
    for page in ("pricing", "plans-starter", "terms", "help"):
        assert "$7.99" in read(f"web/pages/{page}.html") and "$79.90" in read(f"web/pages/{page}.html"), page
    for page in ("pricing", "plans-pro", "terms", "help"):
        assert "$14.99" in read(f"web/pages/{page}.html") and "$149.90" in read(f"web/pages/{page}.html"), page
    app = read("native/shared/src/commonMain/kotlin/co/jecigroup/namesift/billing/Billing.kt")
    assert re.findall(r'"\$([\d.]+)"', app) == ["7.99", "79.90", "14.99", "149.90"]


def test_no_old_price_left():
    files = [ROOT / "web/index.html", ROOT / "web/content.json", *(ROOT / "web/pages").glob("*.html"), *(ROOT / "native").rglob("*.kt")]
    for f in files:
        assert not re.search(r"\$(19|49|190|490)\b(?!\.)", f.read_text(encoding="utf-8")), f.name


def test_faq_explains_cost_and_fair_use():
    page = read("web/pages/pricing.html")
    assert "What does each plan cost?" in page and "What does fair use mean on Pro?" in page
    assert "200 names a month" not in page


def test_starter_has_projects():
    assert E.FEATURES["starter"] == ["library", "pdf", "projects"]


def test_no_page_promises_priority_runs():
    import glob
    files = ["scripts/build_pages.py", "web/index.html", "web/content.json"] + glob.glob("web/pages/*.html")
    for f in files:
        assert "priority run" not in read(f).lower(), f


def test_footer_full_report_is_a_normal_link():
    import glob
    source = read("scripts/build_pages.py")
    assert '<a href="/plans/full-report">Full report</a>' in source
    assert 'Full report <em data-soon="report">Coming soon</em>' not in source
    pages = ["web/index.html"] + glob.glob("web/pages/*.html")
    for page in pages:
        html = read(page)
        foot = html.split('class="sitefoot"', 1)[1].split("</footer>", 1)[0]
        assert '<a href="/plans/full-report">Full report</a>' in foot, page
        assert "Coming soon" not in foot, page
        assert 'data-soon="report"' not in foot, page


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
@pytest.mark.parametrize("plan,features,limit", [("starter", E.FEATURES["starter"], 2), ("pro", E.FEATURES["pro"], 5),
                                                 ("report", E.FEATURES["report"], 0), ("starter", ["library", "pdf"], 0)])
def test_project_limit_per_plan(plan, features, limit):
    js = """
      const store = {'brandstorm.plan.v1': JSON.stringify({plan: %s, features: %s, session: 's', checked: Date.now()})};
      global.localStorage = {getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = v; }, removeItem: k => { delete store[k]; }};
      global.document = {readyState: 'complete', getElementById: () => null, addEventListener() {}};
      global.window = {BrandStormResults: {esc: s => s}};
      require(%s);
      console.log(window.BrandStormLibrary.maxProjects());
    """ % (json.dumps(plan), json.dumps(features), json.dumps(str(ROOT / "web/library.js")))
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=20)
    assert out.stdout.strip() == str(limit), out.stderr
