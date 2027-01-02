"""Full Report deep screen: sources, variants, analysis, verdict, budget."""

import json
from unittest import mock

from brandstorm.deep import analysis, report, sources, variants


def j(obj, status=200):
    return (status, json.dumps(obj).encode(), "")


# ---------- sources ----------

def test_github_exact_repo_found_and_link_kept():
    data = {"total_count": 2, "items": [
        {"name": "namesift", "full_name": "acme/namesift", "html_url": "https://github.com/acme/namesift",
         "stargazers_count": 250},
        {"name": "other", "full_name": "x/other", "html_url": "https://evil.example/x", "stargazers_count": 1}]}
    with mock.patch.object(sources, "http_get", lambda *a, **k: j(data)):
        out = sources.github_repos("NameSift", "namesift")
    assert out["status"] == "ok" and out["exact"] and out["count"] == 2
    assert out["hits"][0]["url"] == "https://github.com/acme/namesift"
    assert out["hits"][1]["url"] is None  # off-site link dropped


def test_rate_limited_source_is_unknown_never_clear():
    with mock.patch.object(sources, "http_get", lambda *a, **k: (403, b"{}", "")):
        out = sources.github_repos("NameSift", "namesift")
    assert out["status"] == "unknown" and "403" in out["error"] and not out["exact"]


def test_odd_shape_is_unknown():
    with mock.patch.object(sources, "http_get", lambda *a, **k: j({"weird": True})):
        for fn in (sources.npm, sources.gleif, sources.wordpress, sources.wikipedia, sources.sec):
            assert fn("NameSift", "namesift")["status"] == "unknown", fn.__name__


def test_package_404_is_clear_200_is_exact_error_unknown():
    with mock.patch.object(sources, "http_get", lambda *a, **k: (404, b"", "")):
        assert sources.pypi("x", "namesift") == dict(sources.pypi("x", "namesift"), status="ok", exact=False)
    with mock.patch.object(sources, "http_get", lambda *a, **k: (200, b"{}", "")):
        out = sources.crates("x", "namesift")
        assert out["exact"] and out["hits"][0]["url"] == "https://crates.io/crates/namesift"
    with mock.patch.object(sources, "http_get", lambda *a, **k: (None, b"", "TimeoutError")):
        assert sources.pypi("x", "namesift")["status"] == "unknown"


def test_gleif_matches_legal_name_without_suffix_and_skips_inactive_in_risk():
    data = {"meta": {"pagination": {"total": 1}}, "data": [{"id": "5493001KJTIIGC8Y1R12", "attributes": {
        "entity": {"legalName": {"name": "NameSift Holdings, LLC"}, "status": "ACTIVE",
                   "legalAddress": {"city": "Austin", "region": "US-TX", "country": "US"}}}}]}
    with mock.patch.object(sources, "http_get", lambda *a, **k: j(data)):
        out = sources.gleif("NameSift", "namesift")
    assert out["exact"] and out["hits"][0]["url"].startswith("https://search.gleif.org/")


def test_wikipedia_opensearch_parsed():
    data = ["Calm", ["Calm (company)", "Calmness"], ["", ""],
            ["https://en.wikipedia.org/wiki/Calm_(company)", "https://en.wikipedia.org/wiki/Calmness"]]
    with mock.patch.object(sources, "http_get", lambda *a, **k: j(data)):
        out = sources.wikipedia("Calm", "calm")
    assert out["exact"] and out["hits"][0]["title"] == "Calm (company)"


def test_vscode_query_parsed():
    data = {"results": [{"extensions": [{"extensionName": "namesift", "displayName": "NameSift",
                                         "publisher": {"publisherName": "acme"}}]}]}
    with mock.patch.object(sources, "post_json", lambda *a, **k: j(data)):
        out = sources.vscode("NameSift", "namesift")
    assert out["exact"] and "itemName=acme.namesift" in out["hits"][0]["url"]


def test_web_search_without_key_is_manual_with_link(monkeypatch):
    monkeypatch.delenv("BRANDSTORM_SEARCH_KEY", raising=False)
    out = sources.web_search("NameSift", "namesift")
    assert out["status"] == "manual" and out["search_url"].startswith("https://www.google.com/search")


def test_web_search_respects_budget(monkeypatch):
    monkeypatch.setenv("BRANDSTORM_SEARCH_KEY", "test-key")
    b = report.Budget(web=0)
    called = []
    with mock.patch.object(sources, "http_get", lambda *a, **k: called.append(1) or j({})):
        out = sources.web_search("NameSift", "namesift", b)
    assert out["status"] == "skipped" and not called


def test_web_search_keyed_parses_and_counts(monkeypatch):
    monkeypatch.setenv("BRANDSTORM_SEARCH_KEY", "test-key")
    b = report.Budget(web=5)
    data = {"web": {"results": [{"title": "NameSift | Name tool", "url": "https://namesift.io/",
                                 "description": "x"}, {"title": "y", "url": "http://insecure.example"}]}}
    seen = {}

    def fake(url, timeout, headers):
        seen.update(headers)
        return j(data)
    with mock.patch.object(sources, "http_get", fake):
        out = sources.web_search("NameSift", "namesift", b)
    assert out["exact"] and len(out["hits"]) == 1 and b.web_used == 1
    assert seen["X-Subscription-Token"] == "test-key"


def test_manual_sources_never_claim_a_check():
    for s in sources.manual_sources("NameSift"):
        assert s["status"] == "manual" and s["search_url"].startswith("https://") and not s["hits"]


# ---------- variants ----------

def test_variant_checklist_covers_kinds_and_skips_same_spelling():
    vs = variants.checklist("Hermes Organizer")
    kinds = {v["kind"] for v in vs}
    assert {"main_word", "plural", "sound"} <= kinds
    assert vs[0]["variant"] == "hermes"
    assert all(v["variant"].replace(" ", "").lower() != "hermesorganizer" for v in vs)
    assert len(variants.checklist("Quickfix", limit=3)) == 3


# ---------- analysis ----------

def test_strength_levels():
    assert analysis.strength("Best Tax Services")["level"] == "weak"
    assert analysis.strength("Hermes Organizer")["level"] == "medium"
    assert analysis.strength("Qzvorblantix")["level"] == "strong"
    crowded = {"key_words": [{"word": "zentrix", "count": 40, "capped": True}]}
    assert analysis.strength("Zentrix", crowded)["level"] == "medium"


def _base(verdict="clear", matches=None, status="ok", complete=True, com="available"):
    return {"name": "NameSift", "compact": "namesift", "verdict": verdict,
            "uspto": {"status": status, "matches": matches or [], "target_classes": ["009"],
                      "coverage": {"complete": complete, "spellings": []}, "key_words": []},
            "domain": {"tlds": {"com": com}}, "state": {"states": {}}, "apps": {"apple": {}}, "social": {}}


def test_green_only_when_everything_answered_and_nothing_found():
    r = {"base": _base(), "variants": [{"variant": "x", "why": "w", "status": "ok", "exact_marks": []}],
         "sources": [{"key": "npm", "label": "npm", "status": "ok", "hits": []}]}
    assert analysis.verdict(r)["level"] == analysis.GREEN
    r["sources"][0]["status"] = "unknown"
    v = analysis.verdict(r)
    assert v["level"] == analysis.YELLOW and "npm" in v["not_checked"]


def test_partial_uspto_read_is_never_green():
    r = {"base": _base(complete=False), "variants": [], "sources": []}
    assert analysis.verdict(r)["level"] == analysis.YELLOW


def test_exact_mark_in_class_is_red_with_source_link():
    m = {"wordmark": "NAMESIFT", "serial": "9", "kind": "exact", "alive": True, "in_target": True,
         "class_codes": ["009"], "tsdr_url": "https://tsdr.uspto.gov/#caseNumber=9"}
    v = analysis.verdict({"base": _base("conflict", [m]), "variants": [], "sources": []})
    assert v["level"] == analysis.RED and v["riskiest"][0]["url"].startswith("https://tsdr")


def test_sound_alike_variant_in_class_is_red():
    vm = {"wordmark": "NAMEZIFT", "serial": "7", "alive": True, "in_target": True, "class_codes": ["009"]}
    r = {"base": _base(), "variants": [{"variant": "namezift", "why": "Sounds alike", "status": "ok",
                                         "exact_marks": [vm]}], "sources": []}
    assert analysis.verdict(r)["level"] == analysis.RED


def test_riskiest_is_top_three_sorted():
    hits = lambda key: {"key": key, "label": key, "status": "ok", "hits": [{"title": "NameSift", "exact": True}]}
    r = {"base": _base(com="taken"), "variants": [],
         "sources": [hits("npm"), hits("gleif"), hits("wikipedia"), hits("pypi")]}
    v = analysis.verdict(r)
    pts = [x["points"] for x in v["riskiest"]]
    assert len(pts) == 3 and pts == sorted(pts, reverse=True) and v["risk_count"] == 5
    assert v["level"] == analysis.YELLOW


# ---------- full run ----------

def test_full_report_end_to_end_offline(monkeypatch):
    monkeypatch.delenv("BRANDSTORM_SEARCH_KEY", raising=False)
    base = _base()
    base.update(social={"platforms": {"YouTube": {"namesift": "available"}, "X": {"namesift": "unknown"}}},
                state={"states": {"NY": {"check": "live", "exact": False, "query_url": "https://data.ny.gov/x"}}})
    with mock.patch.object(report, "check_name", lambda *a, **k: base), \
         mock.patch.object(report._uspto, "search_marks", lambda *a, **k: ([], "ok")), \
         mock.patch.object(sources, "http_get", lambda *a, **k: (404, b"", "")), \
         mock.patch.object(sources, "post_json", lambda *a, **k: (None, b"", "TimeoutError")):
        out = report.run_full_report("NameSift", classes=["9"])
    assert out["version"] == report.VERSION
    assert out["verdict"]["level"] == analysis.YELLOW  # 404s on search APIs = unknown
    assert out["budget"]["web_searches"]["used"] == 0
    tiers = {m["tier"] for m in out["methods"]}
    assert {"Domains", "USPTO variants", "App stores", "Code", "Business", "Web", "Social handles"} <= tiers
    assert any(m["status"] == "manual" and m["what"] == "Product Hunt" for m in out["methods"])
    assert out["counts"]["searches"] == len(out["methods"])
    assert "attorney" in out["attorney_note"]


def test_budget_caps():
    b = report.Budget(web=2, ai_usd=0.1)
    assert b.take_web() and b.take_web() and not b.take_web()
    assert b.take_ai(0.07) and not b.take_ai(0.07)
    assert b.info()["estimated_cost_usd"] == round(2 * report.WEB_SEARCH_USD + 0.07, 4)


def test_many_marks_with_one_name_collapse_to_one_risk():
    ms = [{"wordmark": "HERMES", "serial": str(i), "alive": True, "in_target": i == 0, "class_codes": ["009"]}
          for i in range(5)]
    r = {"base": _base(), "variants": [{"variant": "hermes", "why": "Main word on its own", "status": "ok",
                                         "exact_marks": ms}], "sources": []}
    rs = analysis.risks(r)
    assert len(rs) == 1 and rs[0]["points"] == 80 and rs[0]["more"] == 4 and "4 more" in rs[0]["why"]


# ---------- Starter and Pro deep layers ----------
from brandstorm.deep import layers


def test_layer_for_plans():
    assert layers.layer_for("none") is None and layers.layer_for("report") is None
    assert layers.layer_for("starter") == "starter" and layers.layer_for("pro") == "pro"


def test_heavy_pro_month_keeps_deep_checks_but_fewer_paid_searches():
    assert layers.web_limit("pro", 199) == 5 and layers.web_limit("pro", 200) == 2
    assert layers.web_limit("starter", 0) == 2


def test_pro_layer_has_more_than_starter_and_caches(monkeypatch):
    monkeypatch.delenv("BRANDSTORM_SEARCH_KEY", raising=False)
    layers._cache.clear()
    calls = []
    with mock.patch.object(sources, "http_get", lambda *a, **k: calls.append(1) or (404, b"", "")), \
         mock.patch.object(sources, "post_json", lambda *a, **k: (404, b"", "")), \
         mock.patch.object(report._uspto, "search_marks", lambda *a, **k: ([], "ok")):
        st = layers.run_layer("Brightloom", "starter", {})
        pro = layers.run_layer("Brightloom", "pro", {})
        n = len(calls)
        again = layers.run_layer("Bright loom", "pro", {})
    assert {s["key"] for s in st["sources"]} == {"gleif", "sec", "web"}
    assert len(pro["sources"]) > len(st["sources"]) and pro["variants"] and not st["variants"]
    assert again["cached"] and len(calls) == n
    assert st["budget"]["web_searches"]["cap"] == 2 and pro["budget"]["web_searches"]["cap"] == 5
