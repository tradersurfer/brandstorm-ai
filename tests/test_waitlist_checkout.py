"""Waitlist inbox and Stripe Payment Link config. No network."""

import unittest

from api import plans


class Waitlist(unittest.TestCase):
    def test_address_or_alias_allowed(self):
        self.assertEqual(plans.waitlist_target({"WAITLIST_TO": " a@b.co "}), "a@b.co")
        self.assertEqual(plans.waitlist_target({"WAITLIST_TO": "a1b2c3d4e5f6a7b8c9d0"}), "a1b2c3d4e5f6a7b8c9d0")

    def test_junk_refused(self):
        for bad in ["", "nope", "a@b", "https://evil.example/x", "a b@c.com"]:
            self.assertEqual(plans.waitlist_target({"WAITLIST_TO": bad}), "")


class Plans(unittest.TestCase):
    def test_only_stripe_links_pass(self):
        env = {"STRIPE_LINK_STARTER_MONTH": "https://buy.stripe.com/test_abc",
               "STRIPE_LINK_PRO_MONTH": "https://evil.example/pay",
               "STRIPE_LINK_REPORT": ""}
        self.assertEqual(plans.plan_links(env), {"starter_month": "https://buy.stripe.com/test_abc"})

    def test_no_links_means_waitlist_only(self):
        self.assertEqual(plans.plan_links({}), {})


if __name__ == "__main__":
    unittest.main()


def test_waitlist_sends_signer_a_confirmation():
    html = _site()
    assert "_autoresponse:" in html
    assert "paid plans open.\"" not in html


def test_mobile_edits_icons_menu_footer():
    import json, os
    html = open("web/index.html").read()
    m = json.load(open("web/manifest.webmanifest"))
    srcs = [i["src"] for i in m["icons"]]
    for s in srcs:
        assert os.path.exists(s.lstrip("/")), s
    assert any(i.get("purpose") == "maskable" for i in m["icons"])
    assert "#4b3fe0" not in open("web/icon.svg").read()
    assert 'rel="apple-touch-icon" href="/web/icons/apple-touch-icon.png"' in html
    assert os.path.exists("favicon.ico") and os.path.exists("apple-touch-icon.png")
    assert 'id="menuBtn"' in html and 'id="siteMenu"' in html and "CHECK A NAME ↗" not in html
    assert 'src="/assets/namesift-logo-dark.svg" alt="NameSift"' in html and "BRANDSTORM" not in html and "topbar" in html
    assert 'class="sitefoot"' in html and 'id="statusPill"' in html
    assert "NO INVENTED SIGNALS" not in html and "UNKNOWN MEANS UNKNOWN" not in html
    assert "/assets/namesift-mark.svg" in html and "<rect" not in open("assets/namesift-mark.svg").read()


def _site():
    """All public pages plus the shared scripts, as one string."""
    import glob, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = [os.path.join(root, "web", "index.html")] + sorted(glob.glob(os.path.join(root, "web", "pages", "*.html"))) + sorted(glob.glob(os.path.join(root, "web", "*.js")))
    return "".join(open(f).read() for f in files)


def test_no_hash_links_and_every_page_has_its_own_url():
    import json, os, re, glob
    site = _site()
    assert 'href="#' not in site
    assert "#pricing" not in site and "#unlock" not in site and "#waitlistForm" not in site
    rewrites = {r["source"]: r["destination"] for r in json.load(open("vercel.json"))["rewrites"]}
    for route in ["/how-it-works", "/pricing", "/plans/starter", "/plans/pro", "/plans/full-report", "/library", "/login", "/waitlist", "/about"]:
        dest = rewrites[route]
        assert os.path.exists(dest.lstrip("/")), dest
        html = open(dest.lstrip("/")).read()
        assert html.count("<title>") == 1 and 'name="description"' in html
        assert '<link rel="canonical" href="https://brandstorm.jecigroup.co%s">' % route in html
    titles = [re.search(r"<title>(.*?)</title>", open(f).read()).group(1) for f in ["web/index.html"] + glob.glob("web/pages/*.html")]
    assert len(titles) == len(set(titles))
    # every internal link points at a real page
    for href in set(re.findall(r'href="(/[^"]*)"', site)):
        if href.startswith(("/web/", "/assets/", "/favicon")):
            continue
        assert href == "/" or href in rewrites, href


def test_pages_are_built_from_the_script():
    import subprocess, sys
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'scripts'); import build_pages as b; d = b.build(); import os; bad = [k for k, v in d.items() if open(os.path.join('web', k)).read() != v]; print(bad)"], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]", "Run python3 scripts/build_pages.py: " + out.stdout


def test_policy_pages_have_own_urls_and_footer_links():
    import json as _j
    rewrites = {r["source"]: r["destination"] for r in _j.load(open("vercel.json"))["rewrites"]}
    for path in ("/terms", "/privacy", "/refunds", "/contact"):
        assert path in rewrites
        html = open(rewrites[path].lstrip("/")).read()
        assert 'href="#' not in html
        for link in ('href="/terms"', 'href="/privacy"', 'href="/refunds"', 'href="/contact"'):
            assert link in html
    refunds = open("web/pages/refunds.html").read()
    assert "7 days" in refunds
