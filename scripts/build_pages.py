"""Build BrandStorm's public pages from one layout.

Every page gets its own URL, title and description. No page links to a
"#section" of another page. Run from the repo root:

    python3 scripts/build_pages.py

Sources: web/partials/*.html (content blocks) and the PAGES table below.
Output: web/index.html and web/pages/*.html (served by vercel.json rewrites).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://brandstorm.jecigroup.co"


def part(name):
    with open(os.path.join(ROOT, "web", "partials", name + ".html")) as f:
        return f.read()


MENU = [
    ("/", "Check a name"),
    ("/how-it-works", "How it works"),
    ("/pricing", "Pricing"),
    ("/library", "Your library"),
    ("/login", "Log in"),
    ("/waitlist", "Product news"),
    ("/about", "About"),
]


def header(path):
    nav = "".join(
        '<a href="%s"%s>%s</a>' % (h, ' aria-current="page"' if h == path else "", t.upper())
        for h, t in [("/how-it-works", "How it works"), ("/pricing", "Pricing"), ("/library", "Library")]
    )
    menu = "".join(
        '<a href="%s"%s>%s</a>' % (h, ' aria-current="page"' if h == path else "", t) for h, t in MENU
    ) + '<a href="https://jecigroup.co" rel="noopener">JECI Group ↗</a>'
    return (
        '<header class="wrap top"><a class="brand" href="/"><img src="/assets/brandstorm-logo.svg" alt="BrandStorm B-bolt">'
        '<span>BRANDSTORM<sup class="tm">™</sup><small>NAME WITH CONFIDENCE</small></span></a>'
        '<nav class="nav">' + nav +
        '<button type="button" class="menubtn" id="menuBtn" aria-label="Open menu" aria-expanded="false" aria-controls="siteMenu">'
        '<span></span><span></span><span></span></button></nav>'
        '<div class="sitemenu" id="siteMenu" hidden>' + menu + '</div></header>\n'
    )


FOOTER = """<footer class="sitefoot"><div class="wrap">
<div class="foot-top"><div class="foot-brand"><a class="brand" href="/"><img src="/assets/brandstorm-logo.svg" alt="" width="38" height="38"><span>BRANDSTORM<sup class="tm">™</sup></span></a><p>BrandStorm helps founders check a business name against live trademark, domain, social and state records before they build on it.</p><span class="statuspill" id="statusPill"><i></i><b id="statusText">Free checks open</b></span></div>
<nav class="foot-cols" aria-label="Footer"><div><h4>Product</h4><a href="/">Check a name</a><a href="/how-it-works">How it works</a><a href="/library">Your library</a><a href="/login">Log in</a></div>
<div><h4>Plans</h4><a href="/pricing">Pricing</a><a href="/plans/starter">Starter</a><a href="/plans/pro">Pro</a><a href="/plans/full-report">Full report <em>Coming soon</em></a></div>
<div><h4>Company</h4><a href="/about">About</a><a href="/waitlist">Product news</a><a href="https://jecigroup.co" rel="noopener">JECI Group ↗</a></div></nav></div>
<div class="foot-bar"><span>© 2026 JECI Group, LLC. BrandStorm™ is a JECI Group product.</span><span>Screening information only. Not legal advice or trademark clearance.</span></div>
</div></footer>
"""

START = """<section class="start"><div class="wrap"><div class="eyebrow" style="color:#d5d8ff">Before the big idea gets a big budget</div><h2>Give your name a storm to weather.</h2><a class="startcta" href="/">Check a name ↗</a></div></section>
"""

BILLING = '<div class="billing" hidden><button type="button" data-bill="month" aria-pressed="true">Monthly</button><button type="button" data-bill="year" aria-pressed="false">Yearly · 2 months free</button></div>'

PLANS = {
    "starter": {
        "name": "Starter", "month": "$19", "year": "$190",
        "line": "10 storms/month, 50 name checks. Library and PDF reports.",
        "points": [
            "10 storms a month and 50 name checks",
            "Every check runs domains, live USPTO marks in every class, social handles and state registry links",
            "Save checks to your Library on this device",
            "Download a PDF report of any check to share",
        ],
    },
    "pro": {
        "name": "Pro", "month": "$49", "year": "$490",
        "line": "Unlimited storms with fair use. Five brand projects and priority runs.",
        "points": [
            "Unlimited storms with fair use",
            "Everything in Starter: Library and PDF reports",
            "Group checks into up to 5 brand projects",
            "PDF report for a whole project",
            "Priority runs",
        ],
    },
}


def price_card(key, link):
    p = PLANS[key]
    return (
        '<div class="price" data-plan="%s"><small>%s</small><strong data-month="%s" data-year="%s">%s</strong>'
        '<span class="per" data-month="/month" data-year="/year">/month</span><p>%s</p>'
        '<span class="wait">Coming soon</span><a class="buy" hidden rel="noopener">Check out ↗</a>'
        '<a class="more" href="%s">See %s →</a></div>'
    ) % (key, p["name"], p["month"], p["year"], p["month"], p["line"], link, p["name"])


PRICE_LINE = (
    '<div class="price-line">'
    '<div class="price"><small>Free</small><strong>$0</strong><p>20 name checks a month, no sign-up. One verdict from four live data tiers, plus the app-store manual path.</p><span class="wait">Available now</span><a class="more" href="/">Check a name →</a></div>'
    + price_card("starter", "/plans/starter") + price_card("pro", "/plans/pro") +
    '<div class="price"><small>Full report</small><strong>$29</strong><span class="per">one time</span><p>One deep report for a single brand. No subscription.</p><span class="wait">Coming soon</span><a class="more" href="/plans/full-report">See Full report →</a></div>'
    '</div>'
)


def page_head(eyebrow, title, intro):
    return (
        '<section class="wrap pagehead"><div class="eyebrow">%s</div><h1>%s</h1><p class="lede">%s</p></section>\n'
        % (eyebrow, title, intro)
    )


def plan_page(key):
    p = PLANS[key]
    other = "pro" if key == "starter" else "starter"
    return (
        page_head("Plans / " + p["name"], p["name"] + ".", p["line"]) +
        '<section class="wrap section planpage" data-plan="%s">' % key +
        '<div class="planbox"><strong data-month="%s" data-year="%s">%s</strong><span class="per" data-month="/month" data-year="/year">/month</span>'
        % (p["month"], p["year"], p["month"]) + BILLING +
        '<ul class="plist">' + "".join("<li>%s</li>" % x for x in p["points"]) + '</ul>'
        '<span class="wait">Coming soon</span><a class="buy" hidden rel="noopener">Check out ↗</a>'
        '<p class="hint">Payments run through Stripe. After paying, <a href="/login">log in</a> with the email on your Stripe receipt.</p></div>'
        '<p class="pnav"><a href="/pricing">← All plans</a><a href="/plans/%s">Compare %s →</a></p></section>\n'
        % (other, PLANS[other]["name"])
    )


WAITLIST_FORM = """<section class="wrap section"><form class="waitlist" id="waitlistForm" novalidate><label for="waitEmail">Get told when new features ship</label><div class="waitline"><input id="waitEmail" type="email" required maxlength="254" autocomplete="email" inputmode="email" placeholder="you@email.com"><select id="waitPlan" aria-label="What you're interested in"><option value="any">Any plan</option><option value="starter">Starter</option><option value="pro">Pro</option><option value="report">Full report</option></select><button type="submit" id="waitBtn">JOIN ↗</button></div><input class="hp" id="waitWebsite" tabindex="-1" autocomplete="off" aria-hidden="true" placeholder="Leave this empty"><p class="hint" id="waitMsg" role="status">We'll email you when the Full report and new features ship. We don't sell or share your address.</p></form></section>
"""

LOGIN_FORM = """<section class="wrap section"><form class="waitlist" id="loginForm" novalidate><label for="loginEmail">Log in with your email</label><div class="waitline"><input id="loginEmail" type="email" required maxlength="254" autocomplete="email" inputmode="email" placeholder="Email you paid with"><button type="submit" id="loginBtn">LOG IN ↗</button></div><p class="hint" id="loginMsg" role="status">Use the email on your Stripe receipt. We email you a link that logs you in. No password needed.</p><p class="hint" id="loginSoon" hidden>Email log in links are coming soon. For now, your payment email switches your plan on.</p></form><p class="pnav"><a href="/pricing">Not a member yet? See plans →</a></p></section>
"""

HOME_CARDS = """<section class="wrap section"><div class="eyebrow">Explore BrandStorm</div><div class="cards">
<a class="card" href="/how-it-works"><b>How it works</b><span>Four live data tiers and one honest manual path, in one readable investigation.</span><i>Read more →</i></a>
<a class="card" href="/pricing"><b>Pricing</b><span>Your first 20 checks each month are free. Starter is $19 a month and Pro is $49 a month.</span><i>See plans →</i></a>
<a class="card" href="/library"><b>Your library</b><span>Save checks, group them into brand projects and download PDF reports.</span><i>Open library →</i></a>
<a class="card" href="/about"><b>About</b><span>Why BrandStorm won't turn a question mark green.</span><i>About us →</i></a>
</div></section>
"""

PAID_NOTE = '<div class="paidnote" id="paidNote" role="status" hidden><div class="wrap"><strong>Payment received. Thank you.</strong> Stripe has emailed your receipt. <a href="/login">Log in</a> with the email you paid with to switch on Library, PDF and projects on this device. <button type="button" id="paidClose" aria-label="Close">×</button></div></div>\n'

LIB_SCRIPTS = ['/web/results.js', '/web/library.js']

PAGES = [
    {
        "path": "/", "file": "index.html",
        "title": "BrandStorm — Check before you commit.",
        "desc": "Check a business or brand name against live USPTO marks, domains, social handles and state registry links in one search. Screening, not legal clearance. Nothing you search is stored.",
        "top": PAID_NOTE,
        "body": part("hero") + part("results") + part("library") + part("ticker") + part("stats") + HOME_CARDS + part("sample") + START,
        "scripts": LIB_SCRIPTS + ["/web/check.js"],
    },
    {
        "path": "/how-it-works", "file": "pages/how-it-works.html",
        "title": "How it works — BrandStorm",
        "desc": "How BrandStorm checks a name: DNS, live USPTO marks in every class, state registry links, social handles and an app-store manual path. Unknown stays unknown.",
        "body": page_head("How it works", "One name. One honest investigation.", "BrandStorm runs every name through the same checks and tells you what each source actually found.")
        + part("method") + part("truth") + part("sample") + START,
    },
    {
        "path": "/pricing", "file": "pages/pricing.html",
        "title": "Pricing — BrandStorm",
        "desc": "BrandStorm pricing: first check free, Starter $19 a month, Pro $49 a month, Full report coming soon.",
        "body": page_head("Pricing", "Start free. Go deeper when you need to.", "20 checks a month are free. Starter and Pro check out through Stripe. The Full report is coming soon.")
        + '<section class="section pricing"><div class="wrap">' + BILLING + PRICE_LINE
        + '<p class="pnav"><a href="/login">Paid already? Log in →</a><a href="/waitlist">Get product news →</a></p>'
        + '<p class="testnote" id="testNote" hidden>Test mode: checkout uses Stripe\'s test cards and never charges a real card.</p></div></section>\n',
    },
    {
        "path": "/plans/starter", "file": "pages/plans-starter.html",
        "title": "Starter plan — BrandStorm",
        "desc": "BrandStorm Starter: $19 a month or $190 a year. 10 storms a month, 50 name checks, Library and PDF reports.",
        "body": plan_page("starter"),
    },
    {
        "path": "/plans/pro", "file": "pages/plans-pro.html",
        "title": "Pro plan — BrandStorm",
        "desc": "BrandStorm Pro: $49 a month or $490 a year. Unlimited storms with fair use, five brand projects, priority runs.",
        "body": plan_page("pro"),
    },
    {
        "path": "/plans/full-report", "file": "pages/plans-full-report.html",
        "title": "Full report — BrandStorm",
        "desc": "The BrandStorm Full report: one deep report for a single brand, $29 one time. Coming soon.",
        "body": page_head("Plans / Full report", "Full report.", "One deep report for a single brand. $29 one time, no subscription.")
        + '<section class="wrap section planpage"><div class="planbox"><strong>$29</strong><span class="per">one time</span>'
        '<span class="wait">Coming soon</span><p class="hint">The Full report isn\'t on sale yet. Join the list and we\'ll email you when it opens.</p>'
        '<a class="startcta dark" href="/waitlist">Get told when it opens ↗</a></div>'
        '<p class="pnav"><a href="/pricing">← All plans</a></p></section>\n',
    },
    {
        "path": "/library", "file": "pages/library.html",
        "title": "Your library — BrandStorm",
        "desc": "Your saved BrandStorm checks, brand projects and PDF reports. Saved on this device only.",
        "body": part("library").replace('id="library" hidden', 'id="library" data-always')
        + part("results") + '<section class="wrap"><p class="pnav"><a href="/">Check a new name →</a></p></section>\n',
        "scripts": LIB_SCRIPTS + ["/web/check.js"],
    },
    {
        "path": "/login", "file": "pages/login.html",
        "title": "Log in — BrandStorm",
        "desc": "Log in to BrandStorm with the email you paid with. We email you a one-time link. No password.",
        "body": page_head("Members", "Log in.", "Use the email on your Stripe receipt to switch on Library, PDF reports and projects on this device.") + LOGIN_FORM,
        "scripts": LIB_SCRIPTS + ["/web/login.js"],
    },
    {
        "path": "/waitlist", "file": "pages/waitlist.html",
        "title": "Product news — BrandStorm",
        "desc": "Get an email when the BrandStorm Full report and new features ship.",
        "body": page_head("Product news", "Be first to hear what's next.", "Join the list for the Full report and new BrandStorm features. One email when they ship.") + WAITLIST_FORM,
        "scripts": ["/web/waitlist.js"],
    },
    {
        "path": "/about", "file": "pages/about.html",
        "title": "About — BrandStorm",
        "desc": "BrandStorm is a JECI Group product that checks business names against live records. Screening, not legal clearance.",
        "body": page_head("About", "Evidence over enthusiasm.", "A name can sound perfect and still collide with a live mark, a domain, or an existing business. BrandStorm brings the available signals into one readable investigation.")
        + part("truth")
        + '<section class="wrap section prose"><h2>What BrandStorm is</h2><p>BrandStorm is a <a href="https://jecigroup.co" rel="noopener">JECI Group</a> product. It checks the exact name you give it against domains, live USPTO marks in every class and social handles, with state registry links for the states you list.</p>'
        '<h2>What it isn\'t</h2><p>BrandStorm is screening information only. It is not legal advice or trademark clearance. A PRELIMINARY PASS is a screening signal, never a promise that a name is available to register.</p>'
        '<h2>Your searches</h2><p>Nothing you search is stored. Your Library stays in your own browser. BrandStorm\'s servers keep nothing.</p></section>\n'
        + START,
    },
]


def render(pg):
    path = pg["path"]
    canon = SITE + ("" if path == "/" else path)
    scripts = ["/web/site.js"] + pg.get("scripts", [])
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        '<meta name="theme-color" content="#f1f0eb">\n'
        '<title>%s</title>\n<meta name="description" content="%s">\n'
        '<link rel="canonical" href="%s">\n'
        '<meta property="og:title" content="%s">\n<meta property="og:description" content="%s">\n<meta property="og:url" content="%s">\n'
        '<link rel="manifest" href="/web/manifest.webmanifest">\n'
        '<link rel="icon" href="/favicon.ico" sizes="any">\n<link rel="icon" href="/web/icon.svg" type="image/svg+xml">\n'
        '<link rel="apple-touch-icon" href="/web/icons/apple-touch-icon.png">\n'
        '<link rel="stylesheet" href="/web/results.css">\n<link rel="stylesheet" href="/web/site.css">\n'
        '</head>\n<body>\n<!-- Built by scripts/build_pages.py from web/partials. Edit those, then rebuild. -->\n'
        % (pg["title"], pg["desc"], canon, pg["title"], pg["desc"], canon)
        + pg.get("top", "") + header(path) + "<main>\n" + pg["body"] + "</main>\n" + FOOTER
        + '<div id="bsPrint"></div>\n'
        + "".join('<script src="%s"></script>\n' % s for s in scripts)
        + "</body></html>\n"
    )


def build():
    out = {}
    for pg in PAGES:
        html = render(pg)
        out[pg["file"]] = html
    return out


def routes():
    return [(pg["path"], "/web/" + pg["file"]) for pg in PAGES if pg["path"] != "/"]


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "web", "pages"), exist_ok=True)
    for rel, html in build().items():
        with open(os.path.join(ROOT, "web", rel), "w") as f:
            f.write(html)
    if "--routes" in sys.argv:
        for src, dst in routes():
            print(src, dst)
