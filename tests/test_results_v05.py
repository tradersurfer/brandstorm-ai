"""v0.5: main-word trademark search and X as unknown-only."""
import unittest
from unittest import mock

from brandstorm import check
from brandstorm.clearance import social, uspto


class KeyWords(unittest.TestCase):
    def test_compound_names_lean_on_main_word(self):
        self.assertEqual(uspto.key_words("Hermes Organizer"), ["hermes"])
        self.assertEqual(uspto.key_words("BrandStorm AI"), ["brandstorm"])
        self.assertEqual(uspto.key_words("Desert Roast Co"), ["desert", "roast"])

    def test_single_token_names_skip(self):
        for n in ("myCEO", "TaskTidy", "Hermes"):
            self.assertEqual(uspto.key_words(n), [], n)


from tests.test_web_v04 import patched  # noqa: E402


class MainWordVerdict(unittest.TestCase):
    def _search(self, word, nice_class, size=10, alive_only=True, all_words=False):
        if word.lower() == "hermes":
            return ([{"wordmark": "HERMES", "serial": "73152137", "alive": True,
                      "classes": ["042"], "kind": "exact"},
                     {"wordmark": "HERMES PARIS", "serial": "1", "alive": True,
                      "classes": ["025"], "kind": "prefix"}], "ok")
        return [], "ok"

    def test_main_word_marks_hold_the_name(self):
        with patched(self._search):
            us = uspto.check_uspto_all("Hermes Organizer", ["042"])
        self.assertEqual(us["matches"], [])
        kw = us["key_words"][0]
        self.assertEqual((kw["word"], kw["count"]), ("hermes", 1))  # only the exact one-word mark
        self.assertTrue(kw["marks"][0]["in_target"])
        level, reasons = check.verdict({"name": "Hermes Organizer", "uspto": us,
                                        "domain": {"tlds": {"com": "available"}},
                                        "state": {"states": {}}})
        self.assertEqual(level, "caution")
        self.assertIn("HERMES on its own", reasons[0])

    def test_main_word_search_failure_is_unknown(self):
        calls = []

        def search(word, *a, **k):
            calls.append(word)
            return ([], "unknown") if word == "hermes" else ([], "ok")
        with patched(search):
            us = uspto.check_uspto_all("Hermes Organizer", [])
        self.assertEqual(us["key_words"][0]["status"], "unknown")
        level, _ = check.verdict({"name": "Hermes Organizer", "uspto": us,
                                  "domain": {"tlds": {}}, "state": {"states": {}}})
        self.assertEqual(level, "caution")


class XUnknown(unittest.TestCase):
    def test_x_never_reports_taken(self):
        with mock.patch.object(social, "http_get", lambda *a, **k: (200, b"", "")), \
                mock.patch.object(social, "http_get_final",
                                  lambda *a, **k: (200, b"", "https://www.facebook.com/login/", "")):
            r = social.check_social("qzvorblantix")
        self.assertEqual(set(r["platforms"]["X"].values()), {"unknown"})
        self.assertNotIn("X", social.LIVE_PLATFORMS)


if __name__ == "__main__":
    unittest.main()


class WebResultsSheet(unittest.TestCase):
    """The v0.5 sheet keeps the trust contract in its wording."""

    def setUp(self):
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.js = open(os.path.join(root, "web", "results.js")).read()
        self.lib = open(os.path.join(root, "web", "library.js")).read()
        self.html = open(os.path.join(root, "web", "index.html")).read()

    def test_no_clearance_language(self):
        for bad in ("cleared", "is available to register", "safe to use", "guaranteed"):
            self.assertNotIn(bad, self.js.lower())
        self.assertIn("not a green light", self.js)
        self.assertIn("PRELIMINARY PASS", self.js)

    def test_unknown_has_its_own_state(self):
        self.assertIn("Couldn't check", self.js)

    def test_library_is_device_only(self):
        self.assertIn("localStorage", self.lib)
        # Nothing saved leaves the browser: the only network calls are the plan
        # unlock and the email Log in, which send an email or a login token.
        self.assertEqual(self.lib.count("fetch("), 2)
        self.assertIn("fetch('/api/unlock'", self.lib)
        self.assertIn("fetch('/api/login'", self.lib)
        self.assertIn("JSON.stringify({ email: email })", self.lib)
        self.assertIn("PROJECT_LIMITS = { starter: 2, pro: 5 }", self.lib)

    def test_page_loads_sheet_and_library(self):
        for ref in ("/web/results.js", "/web/library.js", "/web/results.css", 'id="bsLibrary"', 'id="bsPrint"'):
            self.assertIn(ref, self.html)
