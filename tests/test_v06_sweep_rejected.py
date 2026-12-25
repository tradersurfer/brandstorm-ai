"""v0.6: all-class USPTO sweep (paging + per-class table) and the on-device
rejected-name record. No network."""

import json
import os
import shutil
import subprocess
import unittest
from unittest import mock

from brandstorm import check
from brandstorm.clearance import uspto

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def src(word, serial, classes, alive=True):
    return {"wordmark": word, "serialNumber": serial, "alive": alive,
            "internationalClass": classes, "statusDescription": "LIVE"}


class Sweep(unittest.TestCase):
    def _pages(self, rows, total=None, ignore_from=False):
        calls = []

        def page(word, offset, size, alive_only=True):
            calls.append(offset)
            start = 0 if ignore_from else offset
            return rows[start:start + size], (len(rows) if total is None else total), None
        return page, calls

    def test_pages_until_everything_is_read(self):
        rows = [src("CALM %d" % i, str(i), ["IC 009"]) for i in range(250)]
        page, calls = self._pages(rows)
        with mock.patch.object(uspto, "_search_page", page):
            sw = uspto.sweep_marks("calm")
        self.assertEqual(calls, [0, 100, 200])
        self.assertEqual((sw["read"], sw["total"], sw["complete"]), (250, 250, True))

    def test_stops_at_page_cap_and_says_partial(self):
        rows = [src("CALM %d" % i, str(i), ["IC 009"]) for i in range(1500)]
        page, calls = self._pages(rows)
        with mock.patch.object(uspto, "_search_page", page):
            sw = uspto.sweep_marks("calm")
        self.assertEqual(len(calls), uspto.SWEEP_PAGES)
        self.assertEqual((sw["read"], sw["total"], sw["complete"]), (100 * uspto.SWEEP_PAGES, 1500, False))

    def test_paging_ignored_is_partial_not_complete(self):
        rows = [src("CALM %d" % i, str(i), ["IC 009"]) for i in range(300)]
        page, calls = self._pages(rows, ignore_from=True)
        with mock.patch.object(uspto, "_search_page", page):
            sw = uspto.sweep_marks("calm")
        self.assertEqual(calls, [0, 100])  # second page repeated the first: stop
        self.assertFalse(sw["complete"])
        self.assertEqual(sw["read"], 100)

    def test_first_page_blocked_is_unknown(self):
        with mock.patch.object(uspto, "_search_page", lambda *a, **k: (None, None, "blocked")):
            sw = uspto.sweep_marks("calm")
        self.assertEqual(sw["status"], "unknown")


class ClassTable(unittest.TestCase):
    def _run(self, rows, total=None):
        def page(word, offset, size, alive_only=True):
            return rows[offset:offset + size], (len(rows) if total is None else total), None
        with mock.patch.object(uspto, "_search_page", page), \
                mock.patch.object(uspto, "search_marks", lambda *a, **k: ([], "ok")):
            return uspto.check_uspto_all("Calm")

    def test_every_class_reported(self):
        r = self._run([src("CALM", "1", ["IC 009"]), src("CALM HEALTH", "2", ["IC 044", "IC 041"])])
        self.assertEqual(len(r["classes"]), 45)
        by = {c["code"]: c for c in r["classes"]}
        self.assertEqual(by["009"]["state"], "exact")
        self.assertEqual(by["044"]["state"], "similar")
        self.assertEqual(by["041"]["state"], "similar")
        self.assertEqual(by["025"]["state"], "none")  # complete read: honestly empty
        self.assertTrue(r["coverage"]["complete"])

    def test_partial_read_never_says_none(self):
        r = self._run([src("CALM", "1", ["IC 009"])], total=5000)
        states = {c["state"] for c in r["classes"]}
        self.assertNotIn("none", states)
        self.assertIn("unchecked", states)
        self.assertFalse(r["coverage"]["complete"])

    def test_partial_read_with_no_exact_is_a_hold_not_a_pass(self):
        us = self._run([src("CALM WATERS CO", "1", ["IC 009"])], total=5000)
        level, reasons = check.verdict({"name": "Calm", "uspto": us, "domain": {"tlds": {"com": "available"}},
                                        "state": {"states": {}}})
        self.assertEqual(level, "caution")
        self.assertTrue(any("not every class was fully read" in x for x in reasons))

    def test_counts_survive_trimming(self):
        rows = [src("CALM", str(i), ["IC %03d" % (i % 45 + 1)]) for i in range(90)]
        r = self._run(rows)
        self.assertEqual(len(r["matches"]), uspto.MATCHES_KEPT)
        self.assertEqual(r["match_counts"]["exact"], 90)
        self.assertEqual(sum(c["exact"] for c in r["classes"]), 90)


class Pages(unittest.TestCase):
    def test_rejected_page_built_and_routed(self):
        html = open(os.path.join(ROOT, "web", "pages", "rejected.html")).read()
        self.assertIn('id="bsRejected"', html)
        self.assertIn('/web/rejected.js', html)
        self.assertNotIn('href="#', html)
        routes = json.load(open(os.path.join(ROOT, "vercel.json")))["rewrites"]
        self.assertIn({"source": "/rejected", "destination": "/web/pages/rejected.html"}, routes)

    def test_home_has_seen_box_and_script(self):
        html = open(os.path.join(ROOT, "web", "index.html")).read()
        self.assertIn('id="checkSeen"', html)
        self.assertLess(html.index('/web/rejected.js'), html.index('/web/check.js'))


@unittest.skipUnless(shutil.which("node"), "node not installed")
class RejectedRecordJS(unittest.TestCase):
    """Runs web/rejected.js in node with a fake localStorage."""

    def run_js(self, body, paid=True):
        script = """
        const store = {};
        global.localStorage = {getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; }};
        global.document = {readyState: 'complete', getElementById: () => null, addEventListener() {}, body: {classList: {add() {}, remove() {}}}};
        global.window = global;
        window.BrandStormLibrary = {canUse: () => %s};
        require(%s);
        const RJ = window.BrandStormRejected;
        const out = (() => { %s })();
        console.log(JSON.stringify(out));
        """ % ("true" if paid else "false", json.dumps(os.path.join(ROOT, "web", "rejected.js")), body)
        res = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=20)
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout.strip().splitlines()[-1])

    def test_reject_and_hold_recorded_with_reasons_and_classes(self):
        out = self.run_js("""
          RJ.record({name: 'myCEO', verdict: 'conflict', reasons: ['Live USPTO mark MYCEO in class 041.'], checked_at: '2026-12-24T10:00:00Z',
                     uspto: {classes: [{code: '041', state: 'exact', exact: 1, similar: 0}, {code: '009', state: 'none'}], coverage: {complete: true}}});
          RJ.record({name: 'Calm', verdict: 'caution', reasons: ['calm.com is in use.'], uspto: {}});
          RJ.record({name: 'Qzvorbl', verdict: 'clear', reasons: []});
          return {list: RJ.load(), seen: !!RJ.find('My CEO'), clear: RJ.find('qzvorbl')};
        """)
        self.assertEqual([e["name"] for e in out["list"]], ["Calm", "myCEO"])
        mc = out["list"][1]
        self.assertEqual(mc["classes"], [{"code": "041", "state": "exact", "exact": 1, "similar": 0}])
        self.assertIn("MYCEO", mc["reasons"][0])
        self.assertTrue(out["seen"])  # spacing and case don't matter
        self.assertIsNone(out["clear"])

    def test_clear_recheck_takes_name_off(self):
        out = self.run_js("""
          RJ.record({name: 'Brightly', verdict: 'conflict', reasons: ['x']});
          const what = RJ.record({name: 'Brightly', verdict: 'clear', reasons: []});
          return {what: what, list: RJ.load()};
        """)
        self.assertEqual(out["what"], "cleared")
        self.assertEqual(out["list"], [])

    def test_free_keeps_last_ten(self):
        out = self.run_js("""
          for (let i = 0; i < 14; i++) RJ.record({name: 'Name' + i, verdict: 'conflict', reasons: []});
          return RJ.load().map(e => e.name);
        """, paid=False)
        self.assertEqual(len(out), 10)
        self.assertEqual(out[0], "Name13")

    def test_paid_keeps_more(self):
        out = self.run_js("""
          for (let i = 0; i < 14; i++) RJ.record({name: 'Name' + i, verdict: 'caution', reasons: []});
          return RJ.load().length;
        """)
        self.assertEqual(out, 14)


if __name__ == "__main__":
    unittest.main()
