"""Dec 26 walkthrough fixes: wording, ™, account links, one storage story, new colors."""
import glob, json, re

PAGES = ["web/index.html"] + glob.glob("web/pages/*.html")


def main(html):
    return html.split("<main>")[1].split("</main>")[0]


def test_no_storm_or_browser_only_wording():
    for p in PAGES:
        html = open(p).read()
        text = re.sub(r"<script.*?</script>", "", html, flags=re.S)
        assert not re.search(r"\bstorms?\b", text, re.I), p
        assert "stays in this browser" not in text and "Put a name under pressure" not in text, p


def test_trademark_symbol_on_the_name():
    # The logo lockup carries its own small TM; the title and app bar add it in text.
    assert "<title>NameSift™" in open("web/index.html").read()
    assert "NameSift<sup>™</sup>" in open("web/app.js").read()


def test_account_has_support_restore_privacy_terms_and_no_anchors():
    html = open("web/pages/login.html").read()
    for href in ("/restore", "/contact", "/privacy", "/terms"):
        assert 'href="%s"' % href in main(html)
    assert "Email log in links are coming soon. For now, your payment email switches your plan on." not in html
    assert 'id="loginForm" novalidate hidden' in html  # the email form shows only once links are on
    r = open("web/pages/restore.html").read()
    assert 'id="loginForm"' in r and "/web/login.js" in r
    v = json.load(open("vercel.json"))
    assert {"source": "/restore", "destination": "/web/pages/restore.html"} in v["rewrites"]
    for p in PAGES:
        assert not re.search(r'href="[^"]*#', main(open(p).read())), p


def test_one_storage_story():
    for p in PAGES:
        t = open(p).read()
        assert "Nothing you search is stored." not in t, p


def test_old_accents_and_bolt_are_gone():
    css = open("web/site.css").read() + open("web/app.css").read()
    for old in ("#d8ff35", "#3448e8", "#ffbf35"):
        assert old not in css
    assert "#ffbf35" not in open("scripts/build_pages.py").read()
    assert "M13 2 4 14h7l-1 8 9-12h-7z" not in open("web/app.js").read()
    assert "font-family:Outfit" in css
