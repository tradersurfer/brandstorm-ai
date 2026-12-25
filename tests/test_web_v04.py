import os
"""v0.4 web: single-name check, all-class USPTO, open-data state lookups. No network."""

import json
import unittest
from unittest import mock

from brandstorm import check
from brandstorm.clearance import state, state_open, uspto


class QueryVariants(unittest.TestCase):
    def test_camel_case_split(self):
        self.assertEqual(uspto.query_variants("myCEO"), ["myCEO", "my CEO"])

    def test_spaced_gets_squashed(self):
        self.assertEqual(uspto.query_variants("My CEO"), ["My CEO", "MyCEO"])

    def test_class_codes(self):
        self.assertEqual(uspto._class_codes(["IC 041", "35"]), ["041", "035"])
        self.assertEqual(uspto._class_codes("041"), ["041"])
        self.assertEqual(uspto._class_codes(None), [])


def page_from(search):
    """Turn a fake search_marks into a fake companion-API page for the sweep."""
    def page(word, offset, size, alive_only=True):
        if offset:
            return [], None, None
        rows, st = search(word, None, size=size, alive_only=alive_only, all_words=True)
        if st != "ok":
            return None, None, "blocked"
        srcs = [{"wordmark": r["wordmark"], "serialNumber": r["serial"], "statusDescription": r.get("status"),
                 "alive": r["alive"], "internationalClass": r.get("classes")} for r in rows]
        return srcs, len(srcs), None
    return page


def patched(search):
    """Patch both the plain search and the sweep's paged search."""
    import contextlib
    stack = contextlib.ExitStack()
    stack.enter_context(mock.patch.object(uspto, "search_marks", search))
    stack.enter_context(mock.patch.object(uspto, "_search_page", page_from(search)))
    return stack


class UsptoAll(unittest.TestCase):
    def _fake(self, hits):
        def fake_search(word, nice_class, size=10, alive_only=True, all_words=False):
            self.assertIsNone(nice_class)  # all-class search
            self.assertTrue(all_words)
            rows = [dict(h) for h in hits if h["alive"] or not alive_only]
            return rows, "ok"
        return fake_search

    def test_exact_in_target_flagged(self):
        hits = [{"wordmark": "MYCEO", "serial": "86493100", "status": "Registered",
                 "alive": True, "classes": ["041"], "kind": "prefix"}]
        with patched(self._fake(hits)):
            r = uspto.check_uspto_all("myCEO", ["041"])
        self.assertEqual(r["status"], "ok")
        self.assertEqual(len(r["matches"]), 1)  # merged across both spellings
        m = r["matches"][0]
        self.assertEqual(m["kind"], "exact")
        self.assertTrue(m["in_target"])
        self.assertTrue(r["exact_live_in_target"])

    def test_blocked_is_unknown_not_clear(self):
        with patched(lambda *a, **k: ([], "unknown")):
            r = uspto.check_uspto_all("myCEO", ["041"])
        self.assertEqual(r["status"], "unknown")
        self.assertEqual(r["matches"], [])


    def test_cancelled_mark_is_history_not_conflict(self):
        hits = [{"wordmark": "MYCEO", "serial": "86493100", "status": "CANCELLED - SECTION 8",
                 "alive": False, "classes": ["IC 041"], "kind": "exact"}]
        with patched(self._fake(hits)):
            r = uspto.check_uspto_all("myCEO", ["041"])
        self.assertEqual(r["matches"], [])
        self.assertEqual(len(r["history"]), 1)
        self.assertEqual(r["history"][0]["class_codes"], ["041"])
        level, reasons = check.verdict({"name": "myCEO", "uspto": r, "domain": {"tlds": {"com": "available"}},
                                        "state": {"states": {}}})
        self.assertEqual(level, "clear")
        self.assertIn("no longer live", reasons[0])


class OpenData(unittest.TestCase):
    def test_norm_drops_entity_words(self):
        self.assertEqual(state_open.norm_entity("MyCEO, LLC"), "myceo")
        self.assertEqual(state_open.norm_entity("The My CEO Company Inc."), "my ceo")

    def test_exact_and_similar(self):
        rows = [{"current_entity_name": "MY CEO LLC", "dos_id": "1"},
                {"current_entity_name": "MYCEO HOLDINGS INC"}]
        out = state_open.classify_rows("myCEO", rows)
        self.assertTrue(out["exact"])
        self.assertEqual(out["evidence"][0]["entity"], "MY CEO LLC")

    def test_http_error_is_unknown(self):
        with mock.patch.object(state_open, "http_get", lambda *a, **k: (503, b"", "")):
            out = state_open.check_open_data("myCEO", "NY")
        self.assertEqual(out["status"], "unknown")
        self.assertIsNone(out["found"])

    def test_live_no_match(self):
        body = json.dumps([{"entityname": "Something Else LLC"}]).encode()
        with mock.patch.object(state_open, "http_get", lambda *a, **k: (200, body, "")):
            out = state_open.check_open_data("myCEO", "CO")
        self.assertEqual(out["status"], "live")
        self.assertFalse(out["found"])

    def test_query_url_uses_full_text(self):
        url = state_open.build_url("NY", "my CEO")
        self.assertTrue(url.startswith("https://data.ny.gov/resource/n9v6-gdp6.json?"))
        self.assertIn("%24q=my+CEO", url)

    def test_state_tier_uses_open_data_only_when_asked(self):
        with mock.patch.object(state_open, "check_open_data",
                               lambda n, c: {"status": "live", "found": False, "exact": False,
                                             "evidence": None, "method": "open-data",
                                             "reason": "x", "source": "NY open data"}):
            on = state.check_state("myCEO", ["NY", "DC"], open_data=True)
        self.assertEqual(on["states"]["NY"]["check"], "live")
        self.assertEqual(on["states"]["DC"]["check"], "manual")
        off = state.check_state("myCEO", ["NY"])
        self.assertEqual(off["states"]["NY"]["check"], "manual")


class Verdict(unittest.TestCase):
    def base(self, matches, targets):
        return {"name": "myCEO", "uspto": {"status": "ok", "matches": matches, "target_classes": targets},
                "domain": {"tlds": {"com": "available"}}, "state": {"states": {}}}

    def test_conflict_in_target(self):
        m = [{"wordmark": "MYCEO", "serial": "1", "kind": "exact", "alive": True,
              "in_target": True, "class_codes": ["041"]}]
        level, _ = check.verdict(self.base(m, ["041"]))
        self.assertEqual(level, "conflict")

    def test_other_class_is_caution(self):
        m = [{"wordmark": "MYCEO", "serial": "1", "kind": "exact", "alive": True,
              "in_target": False, "class_codes": ["041"]}]
        level, reasons = check.verdict(self.base(m, ["009"]))
        self.assertEqual(level, "caution")
        self.assertIn("overlap", reasons[0])

    def test_unknown_uspto_never_clear(self):
        r = self.base([], ["041"])
        r["uspto"]["status"] = "unknown"
        self.assertEqual(check.verdict(r)[0], "caution")

    def test_disclaimer_present(self):
        self.assertIn("not legal advice", check.DISCLAIMER)


if __name__ == "__main__":
    unittest.main()


class RateLimit(unittest.TestCase):
    def test_eleventh_request_in_a_minute_is_refused(self):
        import importlib, sys, os
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        common = importlib.import_module("api._common")
        common._hits.clear()

        class H:
            headers = {"x-forwarded-for": "203.0.113.9, 10.0.0.1"}

        results = [common.rate_limited(H()) for _ in range(11)]
        self.assertEqual(results[:10], [False] * 10)
        self.assertTrue(results[10])
        H.headers = {"x-forwarded-for": "203.0.113.10"}
        self.assertFalse(common.rate_limited(H()))


class TestPublicLanding(unittest.TestCase):
    """The public site (web/index.html) wires the hero form to /api/check
    and never claims more live tiers than the engine has."""

    def setUp(self):
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "web", "index.html")) as f:
            self.html = f.read()

    def test_form_posts_to_check_endpoint(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "check.js")) as f:
            self.assertIn("fetch('/api/check'", f.read())
        self.assertIn('src="/web/check.js"', self.html)
        self.assertNotIn("/api/run", self.html)

    def test_no_five_live_tier_claim(self):
        self.assertIn("<strong>04</strong><span>Live data tiers", self.html)
        self.assertNotIn("five-tier", self.html)

    def test_unbuilt_features_labelled_and_no_checkout(self):
        # Paid plans are live: no "at launch" wording; unbuilt Full report says Coming soon.
        self.assertNotIn("at launch", self.html.lower())
        self.assertNotIn("Waitlist only", self.html)
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "pages", "pricing.html")) as f:
            self.assertGreaterEqual(f.read().count("Coming soon"), 3)
        self.assertIn("Illustrative sample, not a real check", self.html)
        self.assertIn('href="https://jecigroup.co"', self.html)
        self.assertNotIn("checkout.", self.html)


def test_texas_open_data_matches_taxpayer_name():
    import json as _json
    from unittest import mock as _mock
    rows = [{"taxpayer_name": "QUILLMOOR LABS LLC", "taxpayer_address": "1 MAIN ST",
             "right_to_transact_business_code": "A"},
            {"taxpayer_name": "OTHER CO", "taxpayer_address": "QUILLMOOR LABS WAY"}]
    body = _json.dumps(rows).encode()
    with _mock.patch.object(state_open, "http_get", lambda *a, **k: (200, body, "")):
        out = state_open.check_open_data("Quillmoor Labs", "TX")
    assert out["status"] == "live" and out["found"] is True
    assert "data.texas.gov/resource/9cir-efmm.json" in out["query_url"]
    assert "DBA" in out["reason"]
    assert state_open.has_open_data("tx")
