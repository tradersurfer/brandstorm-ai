"""Build NameSift's public pages from one layout.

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
UPDATED = "December 26, 2026"


def contact_line():
    if CONTACT_EMAIL:
        return '<a href="mailto:%s">%s</a>' % (CONTACT_EMAIL, CONTACT_EMAIL)
    return "our support inbox (the address goes here soon)"


def part(name):
    with open(os.path.join(ROOT, "web", "partials", name + ".html")) as f:
        return f.read()


# App badge for "Android app" links (original artwork: navy-to-blue-violet tile,
# white phone with a check mark). Small version for menu and footer links.
def android_badge(size, cls="apkicon"):
    return ('<svg class="%s" viewBox="0 0 48 48" width="%d" height="%d" aria-hidden="true" focusable="false">'
        '<defs><linearGradient id="apkg%d" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1020"/><stop offset=".6" stop-color="#3b2fb8"/><stop offset="1" stop-color="#7b6cff"/></linearGradient></defs>'
        '<rect width="48" height="48" rx="12" fill="url(#apkg%d)"/>'
        '<rect x="15" y="8" width="18" height="32" rx="4" fill="#fff"/>'
        '<rect x="18" y="12" width="12" height="22" rx="1.5" fill="#050b20"/>'
        '<path d="m20 23.5 3 3 5.5-6" fill="none" stroke="#7b6cff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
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
    ("/restore", "Restore a purchase"),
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
        '<div class="topbar"><header class="wrap top"><a class="brand" href="/"><img class="ns-logo" src="/assets/namesift-logo-dark.svg" alt="NameSift" width="150" height="36"></a>'
        '<nav class="nav">' + nav +
        '<button type="button" class="menubtn" id="menuBtn" aria-label="Open menu" aria-expanded="false" aria-controls="siteMenu">'
        '<span></span><span></span><span></span></button></nav>'
        '<div class="sitemenu" id="siteMenu" hidden>' + menu + '</div></header></div>\n'
    )


FOOTER = """<footer class="sitefoot"><div class="wrap">
<div class="foot-top"><div class="foot-brand"><a class="brand" href="/"><img class="ns-logo" src="/assets/namesift-logo-dark.svg" alt="NameSift" width="166" height="40"></a><p>NameSift helps founders check a business name against live trademark, domain, social and state records before they build on it.</p><span class="statuspill" id="statusPill"><i></i><b id="statusText">Free checks open</b></span></div>
<nav class="foot-cols" aria-label="Footer"><div><h4>Product</h4><a href="/">Check a name</a><a href="/how-it-works">How it works</a><a href="/how-we-check">How we check</a><a href="/library">Your library</a><a href="/rejected">Rejected names</a><a href="/android" class="apklink">ICON_SMALLAndroid app</a><a href="/login">Log in</a><a href="/restore">Restore a purchase</a></div>
<div><h4>Plans</h4><a href="/pricing">Pricing</a><a href="/plans/starter">Starter</a><a href="/plans/pro">Pro</a><a href="/plans/full-report">Full report <em data-soon="report">Coming soon</em></a></div>
<div><h4>Company</h4><a href="/about">About</a><a href="/contact">Contact</a><a href="/waitlist">Product news</a><a href="https://jecigroup.co" rel="noopener">JECI Group ↗</a></div>
<div><h4>Policies</h4><a href="/terms">Terms</a><a href="/privacy">Privacy</a><a href="/refunds">Refunds</a></div></nav></div>
<div class="foot-bar"><span>© 2026 JECI Group, LLC. NameSift™ is a JECI Group product.</span><span>Screening information only. Not legal advice or trademark clearance.</span></div>
</div></footer>
"""

START = """<section class="start"><div class="wrap"><div class="eyebrow">Before the big idea gets a big budget</div><h2>Know the name is yours to build on.</h2><a class="startcta" href="/">Check a name ↗</a></div></section>
"""

FOOTER = FOOTER.replace("ICON_SMALL", android_badge(18))

BILLING = '<div class="billing" hidden><button type="button" data-bill="month" aria-pressed="true">Monthly</button><button type="button" data-bill="year" aria-pressed="false">Yearly · 2 months free</button></div>'

PLANS = {
    "starter": {
        "name": "Starter", "month": "$19", "year": "$190",
        "line": "50 name checks a month. Save to your Library and download PDF reports.",
        "points": [
            "50 name checks a month",
            "Every check runs domains, live USPTO marks in every class, social handles and state registry links",
            "Plus registered companies worldwide and US SEC filers with the same name",
            "Save checks to your Library, saved on this device",
            "Download a PDF report of any check to share",
            "Keep up to 200 rejected names with the reasons, plus a PDF of the list",
        ],
    },
    "pro": {
        "name": "Pro", "month": "$49", "year": "$490",
        "line": "Name checks with no monthly cap, with fair use. Five brand projects and priority runs.",
        "points": [
            "Name checks with no monthly cap, with fair use",
            "Everything in Starter: Library and PDF reports",
            "Deeper checks on 200 names a month: sound-alike and plural spellings through USPTO, GitHub, npm, PyPI, WordPress, VS Code and Wikipedia",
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
    '<div class="price"><small>Free</small><strong>$0</strong><p>20 name checks a month, no sign-up. Remembers your last 10 ruled-out names on this device. One verdict from four live data tiers, plus the app-store manual path.</p><span class="wait">Available now</span><a class="more" href="/">Check a name →</a></div>'
    + price_card("starter", "/plans/starter") + price_card("pro", "/plans/pro") +
    '<div class="price" data-plan="report"><small>Full report</small><strong>$29</strong><span class="per">one time</span><p>One deep report for a single brand. No subscription.</p><span class="wait">Coming soon</span><a class="buy" hidden rel="noopener">Check out ↗</a><a class="more" href="/plans/full-report">See Full report →</a></div>'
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
        '<p class="hint">Payments run through Stripe. After you pay, Stripe sends you back here and your plan switches on for that device. Another device? <a href="/restore">Restore a purchase</a>.</p></div>'
        '<p class="pnav"><a href="/pricing">← All plans</a><a href="/plans/%s">Compare %s →</a></p></section>\n'
        % (other, PLANS[other]["name"])
    )


WAITLIST_FORM = """<section class="wrap section"><form class="waitlist" id="waitlistForm" novalidate><label for="waitEmail">Get told when new features ship</label><div class="waitline"><input id="waitEmail" type="email" required maxlength="254" autocomplete="email" inputmode="email" placeholder="you@email.com"><select id="waitPlan" aria-label="What you're interested in"><option value="any">Any plan</option><option value="starter">Starter</option><option value="pro">Pro</option><option value="report">Full report</option></select><button type="submit" id="waitBtn">JOIN ↗</button></div><input class="hp" id="waitWebsite" tabindex="-1" autocomplete="off" aria-hidden="true" placeholder="Leave this empty"><p class="hint" id="waitMsg" role="status">We'll email you when the Full report and new features ship. We don't sell or share your address.</p></form></section>
"""

# One email form, shown only while email log in links are switched on (/api/plans "login").
# Until then a plain note takes its place, so the page never promises an email it can't send.
EMAIL_FORM = (
    '<form class="waitlist acctform" id="loginForm" novalidate hidden><label for="loginEmail">%s</label>'
    '<div class="waitline stack"><input id="loginEmail" type="email" required maxlength="254" autocomplete="email" inputmode="email" placeholder="Email you paid with">'
    '<button type="submit" id="loginBtn">EMAIL ME A LINK ↗</button></div>'
    '<p class="hint" id="loginMsg" role="status">Use the email on your Stripe receipt. We email a link that works once and logs this device in. No password.</p></form>'
    '<p class="hint acctnote" id="loginSoon">%s</p>'
)
SOON = ('Log in by email is switching on soon. Until then, a plan switches on when Stripe sends you back here after checkout. '
        'Paid on another device? <a href="/contact">Contact us</a> from the email you paid with.')

ACCOUNT_BODY = (
    '<section class="wrap section acct"><div class="acct-status" id="acctStatus" role="status"><b>Checking this device…</b></div>'
    '<button type="button" class="startcta dark" id="logoutBtn" hidden>Log out of this device</button>'
    + EMAIL_FORM % ("Log in with your email", SOON) +
    '<nav class="acct-links" aria-label="Account"><a href="/restore">Restore a purchase<span>Bought on another phone or computer</span></a>'
    '<a href="/pricing">Plans and prices<span>Starter, Pro and yearly billing</span></a>'
    '<a href="/contact">Contact support<span>Billing, cancel or a refund</span></a>'
    '<a href="/privacy">Privacy<span>What we keep and what we don\'t</span></a>'
    '<a href="/terms">Terms<span>The rules for using NameSift</span></a>'
    '<a href="/refunds">Refunds<span>Full refund within 7 days</span></a></nav></section>\n'
)

RESTORE_BODY = (
    '<section class="wrap section acct"><div class="acct-status" id="acctStatus" role="status"><b>Checking this device…</b></div>'
    + EMAIL_FORM % ("Restore with your payment email", SOON.replace("Paid on another device? ", "Need it now? ")) +
    '<div class="prose"><h2>When to restore</h2><p>Your plan switches on by itself on the device you paid from. Restore it on a new phone, a second computer, or after you clear the app or browser data.</p>'
    '<h2>Your saved checks</h2><p>Saved checks and ruled-out names live on the device that saved them. NameSift\'s servers keep nothing you search, so a restore brings back your plan, not those lists.</p></div>'
    '<p class="pnav"><a href="/login">← Account</a><a href="/contact">Contact support →</a></p></section>\n'
)


HOME_CARDS = """<section class="wrap section"><div class="eyebrow">Explore NameSift</div><div class="cards">
<a class="card" href="/how-it-works"><b>How it works</b><span>Four live data tiers and one honest manual path, in one readable investigation.</span><i>Read more →</i></a>
<a class="card" href="/pricing"><b>Pricing</b><span>Your first 20 checks each month are free. Starter is $19 a month and Pro is $49 a month, or 2 months free yearly.</span><i>See plans →</i></a>
<a class="card" href="/library"><b>Your library</b><span>Save checks and download PDF reports with Starter or Pro. Pro adds brand projects.</span><i>Open library →</i></a>
<a class="card" href="/about"><b>About</b><span>Why NameSift won't turn a question mark green.</span><i>About us →</i></a>
</div></section>
"""

PAID_NOTE = '<div class="paidnote" id="paidNote" role="status" hidden><div class="wrap"><strong>Payment received. Thank you.</strong> Stripe has emailed your receipt. Open <a href="/login">Account</a> to see your plan on this device. <button type="button" id="paidClose" aria-label="Close">×</button></div></div>\n'

LIB_SCRIPTS = ['/web/results.js', '/web/library.js', '/web/rejected.js']

ANDROID_APK = "/download/NameSift.apk"
ANDROID_VERSION = "1.0 (build 3)"

ANDROID_BODY = (
    '<section class="wrap section planpage"><div class="planbox apkbox">' + ANDROID_ICON +
    '<strong>NameSift for Android</strong><span class="per">Version ' + ANDROID_VERSION + ' · about 13 MB · free</span>'
    '<a class="startcta dark apkbtn" href="' + ANDROID_APK + '" download="NameSift.apk">Download the Android app ↓</a>'
    '<p class="hint">Android 8 or newer. Built for Android, with the same checks and plans as this site.</p></div></section>\n'
    '<section class="wrap section prose"><h2>Install it in 3 steps</h2>'
    '<ol class="steps"><li>Tap <b>Download the Android app</b> on your phone, then open <b>NameSift.apk</b> when it finishes.</li>'
    '<li>If Android asks, tap <b>Settings</b> and turn on <b>Allow from this source</b> for your browser. You only do this once.</li>'
    '<li>Tap <b>Install</b>. If Google Play Protect warns about an unknown app, tap <b>More details</b>, then <b>Install anyway</b>.</li></ol>'
    '<h2>Why the warning?</h2><p>NameSift isn\'t in Google Play yet, so Android asks before installing an app from a website.</p><h2>What\'s in the app</h2><p>The same name checks as this site, made for your phone: Check, Library, Ruled out, Plans and Account. Your saved checks and ruled out names stay on your phone. To switch a paid plan on, log in on the Account tab with the email you paid with.</p><h2>Have the older NameSift app?</h2><p>This version installs next to it. Once you\'re happy with the new one, you can remove the old one.</p>'
    '<h2>On iPhone?</h2><p>The iPhone app is on the way. For now, open NameSift in Safari, tap Share, then <b>Add to Home Screen</b>.</p>'
    '<p class="hint small">Android is a trademark of Google LLC.</p></section>\n'
)


REPORT_BODY = (
    '<section class="wrap section fr" id="frApp">'
    '<div class="fr-gate" id="frGate"><p class="hint" id="frGateText">Checking your Full report…</p>'
    '<p class="pnav" id="frGateLinks" hidden><a href="/login">Log in →</a><a href="/plans/full-report">About the Full report →</a></p></div>'
    '<form class="fr-form" id="frForm" hidden autocomplete="off">'
    '<label for="frName">Name to screen</label><input id="frName" maxlength="80" required placeholder="e.g. Brightloom">'
    '<label for="frClasses">Trademark classes you\'ll sell in <small>(optional, e.g. 9, 42)</small></label><input id="frClasses" inputmode="numeric" placeholder="9, 42">'
    '<label for="frStates">States you\'ll register in <small>(optional, e.g. DC, NC)</small></label><input id="frStates" placeholder="DC, NC">'
    '<p class="hint" id="frCredit"></p>'
    '<button type="submit" class="startcta dark" id="frRun">Run my Full report</button>'
    '<p class="hint small">It takes up to two minutes. Keep this page open. Your report is used only when it finishes.</p>'
    '<p class="err" id="frError" role="alert" hidden></p></form>'
    '<div id="frOut"></div></section>\n'
)


HOW_WE_CHECK = (
    '<section class="wrap section prose howcheck"><ol>' +
    "<li><b>Say what you sell, then pick the classes.</b> Write one sentence on what the name will sit on. Software is class 9 (apps) and class 42 (online software). Add 35 for business services, 41 for courses, 16 for books. Note neighbouring classes where the buyers overlap.</li><li><b>Search the exact name in every class.</b> Search USPTO for the exact name and its spacing variants, live and dead. Open each live record to see the owner, the goods and services, and the status. Dead marks are history, not blockers.</li><li><b>Search similar names.</b> Search the main word and look-alikes: plurals, added letters, sound-alikes and the words reversed. Adding or dropping a letter doesn't create distance from a taken name. Judge by how related the goods are, not by class number alone. NameSift's automatic check flags exact, prefix and sound-alike live marks; still do this step by hand for look-alikes it can miss.</li><li><b>Look for real-world use.</b> Search the web for the name with your industry, and check company pages and directories. A business already trading under the name can have rights even without a registration.</li><li><b>Check state business registries.</b> Search the business database in each state where you'll register or trade, starting with your home state.</li><li><b>Check domains.</b> Start with .com, then the endings you'd use. A page that answers can be parked, and a quiet address can still be registered, so confirm at a registrar before you count on it.</li><li><b>Check social handles.</b> Check the exact handle plus hq and get versions. X, Instagram and TikTok hide the answer from automatic checks, so search those in the app.</li><li><b>Check the app stores.</b> Search the Apple App Store and Google Play for the name and close variants, especially in your category.</li><li><b>Score and decide.</b> Stop when a live mark with the same or a similar name covers related goods, or a company already trades under it in your market. Hold when the only conflicts are unrelated. A preliminary pass means nothing close turned up and the domain and handles you need look open.</li><li><b>Lock it in after a pass.</b> Have a trademark attorney confirm. Then buy the domain and claim the handles the same day, file in the classes from step 1, and keep a dated record of every search.</li>" +
    '</ol><p>Screening is not legal clearance. Talk to a trademark attorney before you file, rename or launch. See <a href="/how-it-works">How it works</a> for what each automatic check covers.</p></section>\n'
)


PAGES = [
    {
        "path": "/", "file": "index.html",
        "title": "NameSift™ — Check before you commit.",
        "desc": "Check a business or brand name against live USPTO marks, domains, social handles and state registry links in one search. Screening, not legal clearance. Nothing you search is stored on our servers.",
        "top": PAID_NOTE,
        "body": part("hero") + part("results") + part("library") + '<div class="bs-web-only">' + part("ticker") + part("stats") + '</div>' + HOME_CARDS + '<div class="bs-web-only">' + part("sample") + '</div>' + START,
        "scripts": LIB_SCRIPTS + ["/web/check.js"],
    },
    {
        "path": "/how-it-works", "file": "pages/how-it-works.html",
        "title": "How it works — NameSift",
        "desc": "How NameSift checks a name: DNS, live USPTO marks in every class, state registry links, social handles and an app-store manual path. Unknown stays unknown.",
        "body": page_head("How it works", "What we check, and how.", "NameSift runs every name through the same checks and tells you what each source actually found.")
        + part("method") + '<section class="wrap section prose"><p>Want the full process, step by step? Read <a href="/how-we-check">How we check a name</a>.</p></section>\n' + part("sample") + part("truth") + START,
    },
    {
        "path": "/pricing", "file": "pages/pricing.html",
        "title": "Pricing — NameSift",
        "desc": "NameSift pricing: first check free, Starter $19 a month, Pro $49 a month, Full report $29 one time.",
        "body": page_head("Pricing", "Start free. Go deeper when you need to.", "20 checks a month are free. Starter, Pro and the $29 Full report check out through Stripe.")
        + '<section class="section pricing"><div class="wrap">' + BILLING + PRICE_LINE
        + '<p class="pnav"><a href="/login">Paid already? Log in →</a><a href="/waitlist">Get product news →</a></p>'
        + '<p class="testnote" id="testNote" hidden>Test mode: checkout uses Stripe\'s test cards and never charges a real card.</p></div></section>\n',
    },
    {
        "path": "/plans/starter", "file": "pages/plans-starter.html",
        "title": "Starter plan — NameSift",
        "desc": "NameSift Starter: $19 a month or $190 a year. 50 name checks a month, Library and PDF reports.",
        "body": plan_page("starter"),
    },
    {
        "path": "/plans/pro", "file": "pages/plans-pro.html",
        "title": "Pro plan — NameSift",
        "desc": "NameSift Pro: $49 a month or $490 a year. Name checks with no monthly cap, five brand projects, priority runs.",
        "body": plan_page("pro"),
    },
    {
        "path": "/plans/full-report", "file": "pages/plans-full-report.html",
        "title": "Full report — NameSift",
        "desc": "The NameSift Full report: one deep report for a single brand, $29 one time.",
        "body": page_head("Plans / Full report", "Full report.", "One deep report for a single brand. $29 one time, no subscription.")
        + '<section class="wrap section planpage"><div class="planbox" data-plan="report"><strong>$29</strong><span class="per">one time</span>'
        '<span class="wait">Coming soon</span><a class="buy startcta dark" hidden rel="noopener">Buy the Full report ↗</a>'
        '<p class="hint" data-sale="report" hidden>One-time payment through Stripe. After checkout you come back logged in and can run your report right away.</p>'
        '<p class="hint" data-soon="report">The Full report isn\'t on sale yet. Join the list and we\'ll email you when it opens.</p>'
        '<a class="startcta dark" href="/waitlist" data-soon="report">Get told when it opens ↗</a></div>'
        '<div class="prose"><h2>What the Full report screens</h2><ul>'
        '<li>Everything in a Pro check: domains, live USPTO marks in every class, state registries, handles and the App Store.</li>'
        '<li>Spellings people confuse: spacing, plurals, sound-alikes and the main word on its own, each through USPTO.</li>'
        '<li>Who already uses the name: registered companies, SEC filers, Wikipedia, GitHub, npm, PyPI, crates.io, WordPress plugins and VS Code extensions.</li>'
        '<li>Name strength and look-alike risk, a green, yellow or red call and the three riskiest conflicts, each with its source.</li>'
        '<li>A methods log of every search, including the ones that found nothing or couldn\'t run, plus a PDF copy.</li></ul>'
        '<p>One name per report. One free re-run of the same name within 7 days. Screening, not legal advice: have a trademark attorney clear a name before you file.</p></div>'
        '<p class="pnav"><a href="/pricing">← All plans</a><a href="/report">Bought one? Run it →</a></p></section>\n',
    },
    {
        "path": "/report", "file": "pages/report.html",
        "title": "Your Full report — NameSift",
        "desc": "Run your NameSift Full report: a deep screen of one name across trademarks, spellings, companies, code registries, app stores and the web.",
        "body": page_head("Full report", "Your Full report.", "A deep screen of one name. Every search is listed, including the ones that found nothing or couldn't run.")
        + REPORT_BODY,
        "scripts": LIB_SCRIPTS + ["/web/report.js"],
    },
    {
        "path": "/library", "file": "pages/library.html",
        "title": "Your library — NameSift",
        "desc": "Your saved NameSift checks, brand projects and PDF reports. Saved on this device only.",
        "body": part("library").replace('id="library" hidden', 'id="library" data-always')
        + part("results") + '<section class="wrap"><p class="pnav"><a href="/rejected">Names you ruled out →</a><a href="/">Check a new name →</a></p></section>\n',
        "scripts": LIB_SCRIPTS + ["/web/check.js"],
    },
    {
        "path": "/rejected", "file": "pages/rejected.html",
        "title": "Rejected names — NameSift",
        "desc": "Names you checked that came back Reject or Hold, with the reasons and trademark classes behind each. Saved on this device only.",
        "body": '<section class="wrap library" id="rejected"><div class="eyebrow">Rejected names / saved on this device</div>'
        '<h2>Names you ruled out.</h2><p class="lede">Every check that comes back Reject or Hold lands here with the reasons and the trademark classes behind it. '
        'Tap a name to open its saved report. Check one of these again and NameSift tells you why it failed before you spend a check. The list is saved on this device. NameSift\'s servers keep nothing you search.</p>'
        '<div id="bsRejected"></div></section>'
        '<section class="wrap results" id="results"><div id="rejReportTop"></div><div id="resultList"></div></section>'
        '<section class="wrap"><p class="pnav"><a href="/library">← Your library</a><a href="/">Check a new name →</a></p></section>\n',
        "scripts": LIB_SCRIPTS + ["/web/check.js"],
    },
    {
        "path": "/login", "file": "pages/login.html",
        "title": "Account — NameSift",
        "desc": "Your NameSift account on this device: your plan, log in, restore a purchase, support and policies.",
        "body": page_head("Account", "Your account.", "Your plan on this device, how to log in, and where to get help.") + ACCOUNT_BODY,
        "scripts": LIB_SCRIPTS + ["/web/login.js"],
    },
    {
        "path": "/restore", "file": "pages/restore.html",
        "title": "Restore a purchase — NameSift",
        "desc": "Switch your NameSift plan on for another phone or computer.",
        "body": page_head("Account / Restore", "Restore a purchase.", "Paid already? Switch your plan on for this phone or computer.") + RESTORE_BODY,
        "scripts": LIB_SCRIPTS + ["/web/login.js"],
    },
    {
        "path": "/waitlist", "file": "pages/waitlist.html",
        "title": "Product news — NameSift",
        "desc": "Get an email when the NameSift Full report and new features ship.",
        "body": page_head("Product news", "Be first to hear what's next.", "Join the list for the Full report and new NameSift features. One email when they ship.") + WAITLIST_FORM,
        "scripts": ["/web/waitlist.js"],
    },
    {
        "path": "/android", "file": "pages/android.html",
        "title": "Android app — NameSift",
        "desc": "Download the free NameSift Android app. Check a business name against live trademark, domain, social and state records from your phone.",
        "body": page_head("Android app", "NameSift on your phone.", "Download the free Android app and check names in one tap.") + ANDROID_BODY + START,
    },
    {
        "path": "/how-we-check", "file": "pages/how-we-check.html",
        "title": "How we check a name — NameSift",
        "desc": "The 10 steps NameSift follows to screen a business name: classes, exact and similar trademarks, real-world use, state registries, domains, handles and app stores.",
        "body": page_head("How we check", "Ten steps before a name is safe to build on.", "The same process we use on every name, including our own. Where NameSift can't check a step automatically, it tells you to do it by hand.")
        + HOW_WE_CHECK + START,
    },
    {
        "path": "/about", "file": "pages/about.html",
        "title": "About — NameSift",
        "desc": "NameSift is a JECI Group product that checks business names against live records. Screening, not legal clearance.",
        "body": page_head("About", "Evidence over enthusiasm.", "A name can sound perfect and still collide with a live mark, a domain, or an existing business. NameSift brings the available signals into one readable investigation.")
        + part("truth")
        + '<section class="wrap section prose"><h2>What NameSift is</h2><p>NameSift is a <a href="https://jecigroup.co" rel="noopener">JECI Group</a> product. It checks the exact name you give it against domains, live USPTO marks in every class and social handles, with state registry links for the states you list.</p>'
        '<h2>What it isn\'t</h2><p>NameSift is screening information only. It is not legal advice or trademark clearance. A PRELIMINARY PASS is a screening signal, never a promise that a name is available to register.</p>'
        '<h2>Your searches</h2><p>Nothing you search is stored on our servers. Checks you save and names you rule out are saved on this device only.</p></section>\n'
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
        "title": "Terms — NameSift",
        "desc": "The terms for using NameSift, the business name screening tool from JECI Group.",
        "body": lambda: policy_body("Policies", "Terms of use.",
            "The plain rules for using NameSift. By running a check or buying a plan, you agree to them.", [
            ("Who we are", ["NameSift is a software product from JECI Group, LLC (\"we\"). It runs at brandstorm.jecigroup.co."]),
            ("What NameSift does", ["NameSift checks a name you type against public sources: USPTO trademark records, domain names, social media handles, Apple App Store listings and some state business registries. It shows what those sources said at the time of the check.",
                "NameSift is screening information only. It is not legal advice, a trademark clearance opinion or a promise that a name is free to use or register. Sources can be incomplete, slow to update or unavailable, and when a source doesn't answer we say so instead of guessing. Talk to a trademark attorney before you file, rename or launch."]),
            ("Plans and limits", ["The Free plan includes 20 name checks a month. Starter ($19 a month or $190 a year) includes 50 checks a month plus your Library and PDF reports. Pro ($49 a month or $490 a year) has no monthly check cap, with fair use, and adds brand projects. The Pricing page shows the current plans.",
                "Every plan has a short per-minute limit to keep the service fast for everyone."]),
            ("Billing", ["Stripe processes payments. Paid plans renew automatically each month or year until you cancel. Prices are in US dollars.",
                "You can cancel anytime by contacting us from the email you paid with at " + contact_line() + ". Your plan stays on until the end of the period you paid for. Refunds follow our <a href=\"/refunds\">Refund policy</a>."]),
            ("Fair use", ["Don't use NameSift to break the law, to overload the service, or to run automated bulk checks through the website. Don't try to get around plan limits or resell results as your own service. We may pause access that does."]),
            ("Results as they are", ["We work to keep results accurate, but NameSift is provided as it is, without guarantees. To the extent the law allows, we are not liable for decisions you make based on a check, and our total liability for any claim is limited to what you paid us in the 12 months before it."]),
            ("Changes", ["We may update NameSift, its plans or these terms. If a change affects what you pay, we'll tell you before it applies. Using NameSift after a change means you accept it."]),
            ("Contact", ["Questions about these terms: " + contact_line() + "."]),
        ]),
    },
    {
        "path": "/privacy", "file": "pages/privacy.html",
        "title": "Privacy — NameSift",
        "desc": "What NameSift collects, what it doesn't, and who it shares data with. Nothing you search is stored on our servers.",
        "body": lambda: policy_body("Policies", "Privacy.",
            "Short version: names you check aren't stored on our servers, your saved checks stay on your device, and we keep only what billing needs.", [
            ("Names you check", ["When you run a check, the name is sent to the public sources that answer it: domain lookups (Google and Cloudflare DNS), the USPTO trademark search, YouTube, LinkedIn and Facebook profile pages, Apple's App Store search and, for states you list, state open-data registries. NameSift does not save the names you check or log them."]),
            ("Your Library", ["Saved checks, ruled-out names and brand projects are saved on your device, in the NameSift app's or your browser's own storage. They never reach our servers. Clearing the app's or browser's data deletes them. PDF reports are made on your device too."]),
            ("Check counter", ["To count free checks, NameSift sets one small cookie (bs_q) that holds this month's count and your plan. It is signed so it can't be edited, it is only sent to NameSift's own server, and it holds no name you checked."]),
            ("Payments and plans", ["Stripe handles checkout and stores your payment details; we never see your card number. To switch on your plan, our server keeps a scrambled (hashed) copy of the email you paid with, your Stripe customer and subscription IDs, and your plan status, in private storage on Vercel."]),
            ("Logging in", ["After checkout, Stripe sends you back to NameSift with a one-time code that logs that device in. If you log in by email, we send a one-time link to the address you enter. We keep scrambled copies of those codes and of your device session (30 days), never the codes themselves. Typing an email alone never switches a plan on."]),
            ("Product news list", ["If you join the Product news list, your email and plan interest go to our inbox through FormSubmit, a form service. We use it only to tell you about NameSift."]),
            ("Who we share with", ["The services above (Stripe, Vercel, FormSubmit, the email service we use for log in links, and the public sources a check asks). We don't sell your data and there is no advertising tracking on the site."]),
            ("Your choices", ["You can ask us to delete the plan records tied to your email, or ask what we hold, at " + contact_line() + "."]),
        ]),
    },
    {
        "path": "/refunds", "file": "pages/refunds.html",
        "title": "Refund policy — NameSift",
        "desc": "NameSift refunds: a full refund within 7 days of any charge, and cancel anytime after that.",
        "body": lambda: policy_body("Policies", "Refund policy.",
            "Full refund within 7 days of a charge. Cancel anytime after that and keep your plan to the end of the period.", [
            ("7-day refund", ["If you ask within 7 days of any NameSift charge, monthly or yearly, we refund that charge in full. No questions needed."]),
            ("After 7 days", ["You can cancel anytime. We don't refund the rest of a period you've already paid for, but your plan stays on until that period ends, and you won't be charged again."]),
            ("How to ask", ["Email " + contact_line() + " from the address you paid with, and say whether you want a refund, a cancel or both. Refunds go back to the card or account you paid with through Stripe, and usually show up within 5 to 10 business days, depending on your bank."]),
        ]),
    },
    {
        "path": "/contact", "file": "pages/contact.html",
        "title": "Contact — NameSift",
        "desc": "How to reach NameSift for help, billing, cancellations and refunds.",
        "body": lambda: policy_body("Contact", "Talk to us.",
            "Questions, billing, a cancel or a refund: we read every message.", [
            ("Email", ["Write to " + contact_line() + ". For billing, use the email you paid with so we can find your plan."]),
            ("Before you write", ["Results look odd? Every check shows which sources answered and which didn't. The <a href=\"/how-it-works\">How it works</a> page explains each one."]),
            ("Company", ["NameSift is a product of <a href=\"https://jecigroup.co\" rel=\"noopener\">JECI Group, LLC</a>, Washington, DC."]),
        ]),
    },
]

# Phone app mode. The app adds "NameSiftApp/" (older builds: "BrandStormApp/") to its user agent; only then
# does the page get html.bs-app (app shell, tabs, drawer) and smooth page changes.
# The public website never matches, so nothing changes for browser visitors.
# Preview it in a phone browser by opening any page with ?bsapp=1 (lasts for that tab).
APP_HEAD = (
    '<script>(function(){try{if(/[?&]bsapp=1/.test(location.search))sessionStorage.setItem("bsapp","1");}catch(e){}'
    'var on=/(brandstorm|namesift)app\\//i.test(navigator.userAgent);try{on=on||sessionStorage.getItem("bsapp")==="1";}catch(e){}'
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
        '<meta property="og:title" content="%s">\n<meta property="og:description" content="%s">\n<meta property="og:url" content="%s">\n<meta property="og:image" content="https://brandstorm.jecigroup.co/assets/namesift-og.png">\n<meta name="twitter:card" content="summary_large_image">\n'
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
