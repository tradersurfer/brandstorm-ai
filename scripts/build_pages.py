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
# Support inbox shown on Contact, Terms, Privacy and Refunds. Empty until the
# owner picks the address; pages then say the inbox is being set up.
CONTACT_EMAIL = "support@jecigroup.co"
UPDATED = "December 25, 2026"


def contact_line():
    if CONTACT_EMAIL:
        return '<a href="mailto:%s">%s</a>' % (CONTACT_EMAIL, CONTACT_EMAIL)
    return "our support inbox (the address goes here soon)"


def part(name):
    with open(os.path.join(ROOT, "web", "partials", name + ".html")) as f:
        return f.read()


# Colorful app badge for "Android app" links (original artwork: green-to-teal tile,
# white phone, gold BrandStorm bolt). Small version for menu and footer links.
def android_badge(size, cls="apkicon"):
    return ('<svg class="%s" viewBox="0 0 48 48" width="%d" height="%d" aria-hidden="true" focusable="false">'
        '<defs><linearGradient id="apkg%d" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3ddc84"/><stop offset=".55" stop-color="#16b8a6"/><stop offset="1" stop-color="#3448e8"/></linearGradient></defs>'
        '<rect width="48" height="48" rx="12" fill="url(#apkg%d)"/>'
        '<rect x="15" y="8" width="18" height="32" rx="4" fill="#fff"/>'
        '<rect x="18" y="12" width="12" height="22" rx="1.5" fill="#050b20"/>'
        '<path d="M25.5 14.5 20 23.5h4l-1.5 7.5 6-9.5h-4z" fill="#ffbf35"/>'
        '<circle cx="24" cy="37" r="1.4" fill="#050b20"/></svg>') % (cls, size, size, size, size)

ANDROID_ICON = android_badge(64, "droid")
ANDROID_LINK = android_badge(20) + 'Android app'


MENU = [
    ("/", "Check a name"),
    ("/how-it-works", "How it works"),
    ("/how-we-check", "How we check"),
    ("/pricing", "Pricing"),
    ("/library", "Your library"),
    ("/rejected", "Rejected names"),
    ("/login", "Log in"),
    ("/waitlist", "Product news"),
    ("/android", ANDROID_LINK),
    ("/about", "About"),
    ("/contact", "Contact"),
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
<nav class="foot-cols" aria-label="Footer"><div><h4>Product</h4><a href="/">Check a name</a><a href="/how-it-works">How it works</a><a href="/how-we-check">How we check</a><a href="/library">Your library</a><a href="/rejected">Rejected names</a><a href="/android" class="apklink">ICON_SMALLAndroid app</a><a href="/login">Log in</a></div>
<div><h4>Plans</h4><a href="/pricing">Pricing</a><a href="/plans/starter">Starter</a><a href="/plans/pro">Pro</a><a href="/plans/full-report">Full report <em>Coming soon</em></a></div>
<div><h4>Company</h4><a href="/about">About</a><a href="/contact">Contact</a><a href="/waitlist">Product news</a><a href="https://jecigroup.co" rel="noopener">JECI Group ↗</a></div>
<div><h4>Policies</h4><a href="/terms">Terms</a><a href="/privacy">Privacy</a><a href="/refunds">Refunds</a></div></nav></div>
<div class="foot-bar"><span>© 2026 JECI Group, LLC. BrandStorm™ is a JECI Group product.</span><span>Screening information only. Not legal advice or trademark clearance.</span></div>
</div></footer>
"""

START = """<section class="start"><div class="wrap"><div class="eyebrow" style="color:#d5d8ff">Before the big idea gets a big budget</div><h2>Give your name a storm to weather.</h2><a class="startcta" href="/">Check a name ↗</a></div></section>
"""

FOOTER = FOOTER.replace("ICON_SMALL", android_badge(18))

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
            "Keep up to 200 rejected names with the reasons, plus a PDF of the list",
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
    '<div class="price"><small>Free</small><strong>$0</strong><p>20 name checks a month, no sign-up. Remembers your last 10 rejected names. One verdict from four live data tiers, plus the app-store manual path.</p><span class="wait">Available now</span><a class="more" href="/">Check a name →</a></div>'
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

LIB_SCRIPTS = ['/web/results.js', '/web/library.js', '/web/rejected.js']

ANDROID_APK = "/download/BrandStorm.apk"
ANDROID_VERSION = "0.2.8"

ANDROID_BODY = (
    '<section class="wrap section planpage"><div class="planbox apkbox">' + ANDROID_ICON +
    '<strong>BrandStorm for Android</strong><span class="per">Version ' + ANDROID_VERSION + ' · about 3.5 MB · free</span>'
    '<a class="startcta dark apkbtn" href="' + ANDROID_APK + '" download="BrandStorm.apk">Download the Android app ↓</a>'
    '<p class="hint">Android 8 or newer. Same checks, plans and log in as this site.</p></div></section>\n'
    '<section class="wrap section prose"><h2>Install it in 3 steps</h2>'
    '<ol class="steps"><li>Tap <b>Download the Android app</b> on your phone, then open <b>BrandStorm.apk</b> when it finishes.</li>'
    '<li>If Android asks, tap <b>Settings</b> and turn on <b>Allow from this source</b> for your browser. You only do this once.</li>'
    '<li>Tap <b>Install</b>. If Google Play Protect warns about an unknown app, tap <b>More details</b>, then <b>Install anyway</b>.</li></ol>'
    '<h2>Why the warning?</h2><p>BrandStorm isn\'t in Google Play yet, so Android asks before installing an app from a website. The app opens BrandStorm full screen and keeps your plan, library and log in the same as the site.</p>'
    '<h2>On iPhone?</h2><p>The iPhone app is on the way. For now, open BrandStorm in Safari, tap Share, then <b>Add to Home Screen</b>.</p>'
    '<p class="hint small">Android is a trademark of Google LLC.</p></section>\n'
)


HOW_WE_CHECK = (
    '<section class="wrap section prose howcheck"><ol>' +
    "<li><b>Say what you sell, then pick the classes.</b> Write one sentence on what the name will sit on. Software is class 9 (apps) and class 42 (online software). Add 35 for business services, 41 for courses, 16 for books. Note neighbouring classes where the buyers overlap.</li><li><b>Search the exact name in every class.</b> Search USPTO for the exact name and its spacing variants, live and dead. Open each live record to see the owner, the goods and services, and the status. Dead marks are history, not blockers.</li><li><b>Search similar names.</b> Search the main word and look-alikes: plurals, added letters, sound-alikes and the words reversed. Adding a letter doesn't create distance, so BrandStormy reads the same as BRANDSTORM. Judge by how related the goods are, not by class number alone. BrandStorm's automatic check matches the exact name today, so do this step by hand.</li><li><b>Look for real-world use.</b> Search the web for the name with your industry, and check company pages and directories. A business already trading under the name can have rights even without a registration.</li><li><b>Check state business registries.</b> Search the business database in each state where you'll register or trade, starting with your home state.</li><li><b>Check domains.</b> Start with .com, then the endings you'd use. A page that answers can be parked, and a quiet address can still be registered, so confirm at a registrar before you count on it.</li><li><b>Check social handles.</b> Check the exact handle plus hq and get versions. X, Instagram and TikTok hide the answer from automatic checks, so search those in the app.</li><li><b>Check the app stores.</b> Search the Apple App Store and Google Play for the name and close variants, especially in your category.</li><li><b>Score and decide.</b> Stop when a live mark with the same or a similar name covers related goods, or a company already trades under it in your market. Hold when the only conflicts are unrelated. A preliminary pass means nothing close turned up and the domain and handles you need look open.</li><li><b>Lock it in after a pass.</b> Have a trademark attorney confirm. Then buy the domain and claim the handles the same day, file in the classes from step 1, and keep a dated record of every search.</li>" +
    '</ol><p>Screening is not legal clearance. Talk to a trademark attorney before you file, rename or launch. See <a href="/how-it-works">How it works</a> for what each automatic check covers.</p></section>\n'
)


PAGES = [
    {
        "path": "/", "file": "index.html",
        "title": "BrandStorm — Check before you commit.",
        "desc": "Check a business or brand name against live USPTO marks, domains, social handles and state registry links in one search. Screening, not legal clearance. Nothing you search is stored.",
        "top": PAID_NOTE,
        "body": part("hero") + part("results") + part("library") + '<div class="bs-web-only">' + part("ticker") + part("stats") + '</div>' + HOME_CARDS + '<div class="bs-web-only">' + part("sample") + '</div>' + START,
        "scripts": LIB_SCRIPTS + ["/web/check.js"],
    },
    {
        "path": "/how-it-works", "file": "pages/how-it-works.html",
        "title": "How it works — BrandStorm",
        "desc": "How BrandStorm checks a name: DNS, live USPTO marks in every class, state registry links, social handles and an app-store manual path. Unknown stays unknown.",
        "body": page_head("How it works", "One name. One honest investigation.", "BrandStorm runs every name through the same checks and tells you what each source actually found.")
        + part("method") + '<section class="wrap section prose"><p>Want the full process, step by step? Read <a href="/how-we-check">How we check a name</a>.</p></section>\n' + part("truth") + part("sample") + START,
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
        + part("results") + '<section class="wrap"><p class="pnav"><a href="/rejected">Names you ruled out →</a><a href="/">Check a new name →</a></p></section>\n',
        "scripts": LIB_SCRIPTS + ["/web/check.js"],
    },
    {
        "path": "/rejected", "file": "pages/rejected.html",
        "title": "Rejected names — BrandStorm",
        "desc": "Names you checked that came back Reject or Hold, with the reasons and trademark classes behind each. Saved on this device only.",
        "body": '<section class="wrap library" id="rejected"><div class="eyebrow">Rejected names / saved on this device</div>'
        '<h2>Names you ruled out.</h2><p class="lede">Every check that comes back Reject or Hold lands here with the reasons and the trademark classes behind it. '
        'Check one of these again and BrandStorm tells you why it failed before you spend a check. It stays in this browser. BrandStorm\'s servers keep nothing.</p>'
        '<div id="bsRejected"></div></section>'
        '<section class="wrap"><p class="pnav"><a href="/library">← Your library</a><a href="/">Check a new name →</a></p></section>\n',
        "scripts": LIB_SCRIPTS,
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
        "path": "/android", "file": "pages/android.html",
        "title": "Android app — BrandStorm",
        "desc": "Download the free BrandStorm Android app. Check a business name against live trademark, domain, social and state records from your phone.",
        "body": page_head("Android app", "BrandStorm on your phone.", "Download the free Android app and check names in one tap.") + ANDROID_BODY + START,
    },
    {
        "path": "/how-we-check", "file": "pages/how-we-check.html",
        "title": "How we check a name — BrandStorm",
        "desc": "The 10 steps BrandStorm follows to screen a business name: classes, exact and similar trademarks, real-world use, state registries, domains, handles and app stores.",
        "body": page_head("How we check", "Ten steps before a name is safe to build on.", "The same process we use on every name, including our own. Where BrandStorm can't check a step automatically, it tells you to do it by hand.")
        + HOW_WE_CHECK + START,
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



def policy_body(eyebrow, title, intro, sections):
    body = "".join("<h2>%s</h2>%s" % (h, "".join("<p>%s</p>" % para for para in paras)) for h, paras in sections)
    return (page_head(eyebrow, title, intro)
            + '<section class="wrap section prose">' + body
            + '<p><small>Last updated %s.</small></p></section>\n' % UPDATED)


POLICY_PAGES = [
    {
        "path": "/terms", "file": "pages/terms.html",
        "title": "Terms — BrandStorm",
        "desc": "The terms for using BrandStorm, the business name screening tool from JECI Group.",
        "body": lambda: policy_body("Policies", "Terms of use.",
            "The plain rules for using BrandStorm. By running a check or buying a plan, you agree to them.", [
            ("Who we are", ["BrandStorm is a software product from JECI Group, LLC (\"we\"). It runs at brandstorm.jecigroup.co."]),
            ("What BrandStorm does", ["BrandStorm checks a name you type against public sources: USPTO trademark records, domain names, social media handles, Apple App Store listings and some state business registries. It shows what those sources said at the time of the check.",
                "BrandStorm is screening information only. It is not legal advice, a trademark clearance opinion or a promise that a name is free to use or register. Sources can be incomplete, slow to update or unavailable, and when a source doesn't answer we say so instead of guessing. Talk to a trademark attorney before you file, rename or launch."]),
            ("Plans and limits", ["The Free plan includes 20 name checks a month. Starter ($19 a month or $190 a year) includes 50 checks a month plus your Library and PDF reports. Pro ($49 a month or $490 a year) has no monthly check cap, with fair use, and adds brand projects. The Pricing page shows the current plans.",
                "Every plan has a short per-minute limit to keep the service fast for everyone."]),
            ("Billing", ["Stripe processes payments. Paid plans renew automatically each month or year until you cancel. Prices are in US dollars.",
                "You can cancel anytime by contacting us from the email you paid with at " + contact_line() + ". Your plan stays on until the end of the period you paid for. Refunds follow our <a href=\"/refunds\">Refund policy</a>."]),
            ("Fair use", ["Don't use BrandStorm to break the law, to overload the service, or to run automated bulk checks through the website. Don't try to get around plan limits or resell results as your own service. We may pause access that does."]),
            ("Results as they are", ["We work to keep results accurate, but BrandStorm is provided as it is, without guarantees. To the extent the law allows, we are not liable for decisions you make based on a check, and our total liability for any claim is limited to what you paid us in the 12 months before it."]),
            ("Changes", ["We may update BrandStorm, its plans or these terms. If a change affects what you pay, we'll tell you before it applies. Using BrandStorm after a change means you accept it."]),
            ("Contact", ["Questions about these terms: " + contact_line() + "."]),
        ]),
    },
    {
        "path": "/privacy", "file": "pages/privacy.html",
        "title": "Privacy — BrandStorm",
        "desc": "What BrandStorm collects, what it doesn't, and who it shares data with. Nothing you search is stored.",
        "body": lambda: policy_body("Policies", "Privacy.",
            "Short version: names you check aren't stored, your Library stays on your device, and we keep only what billing needs.", [
            ("Names you check", ["When you run a check, the name is sent to the public sources that answer it: domain lookups (Google and Cloudflare DNS), the USPTO trademark search, YouTube, LinkedIn and Facebook profile pages, Apple's App Store search and, for states you list, state open-data registries. BrandStorm does not save the names you check or log them."]),
            ("Your Library", ["Saved checks, rejected names, brand projects and PDF reports live in your own browser's storage on that device. They never reach our servers. Clearing your browser data deletes them."]),
            ("Check counter", ["To count free checks, BrandStorm sets one small cookie (bs_q) that holds this month's count and your plan. It is signed so it can't be edited, it is only sent to BrandStorm's own server, and it holds no name you checked."]),
            ("Payments and plans", ["Stripe handles checkout and stores your payment details; we never see your card number. To switch on your plan, our server keeps a scrambled (hashed) copy of the email you paid with, your Stripe customer and subscription IDs, and your plan status, in private storage on Vercel."]),
            ("Log in emails", ["If you log in by email, we send a one-time link to the address you enter. We keep a scrambled copy of the link and of your device session (30 days), not the link itself."]),
            ("Product news list", ["If you join the Product news list, your email and plan interest go to our inbox through FormSubmit, a form service. We use it only to tell you about BrandStorm."]),
            ("Who we share with", ["The services above (Stripe, Vercel, FormSubmit, the email service we use for log in links, and the public sources a check asks). We don't sell your data and there is no advertising tracking on the site."]),
            ("Your choices", ["You can ask us to delete the plan records tied to your email, or ask what we hold, at " + contact_line() + "."]),
        ]),
    },
    {
        "path": "/refunds", "file": "pages/refunds.html",
        "title": "Refund policy — BrandStorm",
        "desc": "BrandStorm refunds: a full refund within 7 days of any charge, and cancel anytime after that.",
        "body": lambda: policy_body("Policies", "Refund policy.",
            "Full refund within 7 days of a charge. Cancel anytime after that and keep your plan to the end of the period.", [
            ("7-day refund", ["If you ask within 7 days of any BrandStorm charge, monthly or yearly, we refund that charge in full. No questions needed."]),
            ("After 7 days", ["You can cancel anytime. We don't refund the rest of a period you've already paid for, but your plan stays on until that period ends, and you won't be charged again."]),
            ("How to ask", ["Email " + contact_line() + " from the address you paid with, and say whether you want a refund, a cancel or both. Refunds go back to the card or account you paid with through Stripe, and usually show up within 5 to 10 business days, depending on your bank."]),
        ]),
    },
    {
        "path": "/contact", "file": "pages/contact.html",
        "title": "Contact — BrandStorm",
        "desc": "How to reach BrandStorm for help, billing, cancellations and refunds.",
        "body": lambda: policy_body("Contact", "Talk to us.",
            "Questions, billing, a cancel or a refund: we read every message.", [
            ("Email", ["Write to " + contact_line() + ". For billing, use the email you paid with so we can find your plan."]),
            ("Before you write", ["Results look odd? Every check shows which sources answered and which didn't. The <a href=\"/how-it-works\">How it works</a> page explains each one."]),
            ("Company", ["BrandStorm is a product of <a href=\"https://jecigroup.co\" rel=\"noopener\">JECI Group, LLC</a>, Washington, DC."]),
        ]),
    },
]

# Phone app mode. The BrandStorm app adds "BrandStormApp/" to its user agent; only then
# does the page get html.bs-app (app shell, tabs, drawer) and smooth page changes.
# The public website never matches, so nothing changes for browser visitors.
# Preview it in a phone browser by opening any page with ?bsapp=1 (lasts for that tab).
APP_HEAD = (
    '<script>(function(){try{if(/[?&]bsapp=1/.test(location.search))sessionStorage.setItem("bsapp","1");}catch(e){}'
    'var on=/BrandStormApp\\//.test(navigator.userAgent);try{on=on||sessionStorage.getItem("bsapp")==="1";}catch(e){}'
    'if(on){var d=document.documentElement;d.classList.add("bs-app");'
    'var s=document.createElement("style");s.textContent="@view-transition{navigation:auto}";document.head.appendChild(s);'
    'var m=document.querySelector("meta[name=theme-color]");if(m)m.content="#050b20";}})();</script>\n'
)


def render(pg):
    path = pg["path"]
    canon = SITE + ("" if path == "/" else path)
    scripts = ["/web/site.js"] + pg.get("scripts", []) + ["/web/app.js"]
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
        '%s'
        '<link rel="stylesheet" href="/web/results.css">\n<link rel="stylesheet" href="/web/site.css">\n<link rel="stylesheet" href="/web/app.css">\n'
        '</head>\n<body>\n<!-- Built by scripts/build_pages.py from web/partials. Edit those, then rebuild. -->\n'
        % (pg["title"], pg["desc"], canon, pg["title"], pg["desc"], canon, APP_HEAD)
        + pg.get("top", "") + header(path) + "<main>\n" + pg["body"] + "</main>\n" + FOOTER
        + '<div id="bsPrint"></div>\n'
        + "".join('<script src="%s"></script>\n' % s for s in scripts)
        + "</body></html>\n"
    )


def all_pages():
    return PAGES + [dict(pg, body=pg["body"]()) for pg in POLICY_PAGES]


def build():
    out = {}
    for pg in all_pages():
        html = render(pg)
        out[pg["file"]] = html
    return out


def routes():
    return [(pg["path"], "/web/" + pg["file"]) for pg in all_pages() if pg["path"] != "/"]


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "web", "pages"), exist_ok=True)
    for rel, html in build().items():
        with open(os.path.join(ROOT, "web", rel), "w") as f:
            f.write(html)
    if "--routes" in sys.argv:
        for src, dst in routes():
            print(src, dst)
