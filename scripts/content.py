"""One source for NameSift's reference content.

Industries, trademark classes, state registries, guides, help answers and the
sample report all live here. scripts/build_pages.py turns them into web pages,
the browser data files (web/data.js, web/content.json) and the same JSON the
native Android app ships with, so the site and the app never say two things.

Rules: plain words, true today, no invented numbers or reviews. A guide that
leans on an outside fact names the page it came from in "sources".
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from brandstorm.clearance.registries import REGISTRIES  # noqa: E402
from brandstorm.clearance.state_open import DATASETS  # noqa: E402

# ---------------------------------------------------------------- classes
# code, short name (same words the results use), what sits in it.
CLASSES = [
    ("001", "Chemicals", "Chemicals for industry, science and farming, raw plastics and fertilizers."),
    ("002", "Paints", "Paints, varnishes, wood stains, dyes and printer ink."),
    ("003", "Cosmetics & cleaning", "Makeup, skin and hair care, soap, perfume, laundry and cleaning products."),
    ("004", "Oils & fuels", "Fuel, motor oil, lubricants, candles and wax."),
    ("005", "Medicine & supplements", "Medicine, vitamins and supplements, medical foods, bandages and disinfectants."),
    ("006", "Metal goods", "Metal building parts, locks, pipes, cans and small hardware."),
    ("007", "Machines", "Power tools, motors, farm and factory machines, vacuums and dishwashers."),
    ("008", "Hand tools", "Hand tools, knives, cutlery and razors."),
    ("009", "Software & electronics", "Apps and downloadable software, phones, computers, cameras, batteries and headphones."),
    ("010", "Medical devices", "Medical, dental and massage devices, braces and hearing aids."),
    ("011", "Lighting & appliances", "Lamps, stoves, fridges, heaters, air conditioners, sinks and grills."),
    ("012", "Vehicles", "Cars, bikes, boats, scooters and their parts."),
    ("013", "Firearms & fireworks", "Firearms, ammunition, explosives and fireworks."),
    ("014", "Jewelry & watches", "Jewelry, watches, precious metals and key rings."),
    ("015", "Music instruments", "Musical instruments, their stands and accessories."),
    ("016", "Paper & print", "Books, magazines, stickers, stationery, posters and packaging paper."),
    ("017", "Rubber & plastics", "Rubber, insulation, seals, hoses and plastics used in manufacturing."),
    ("018", "Bags & leather", "Handbags, backpacks, luggage, wallets, umbrellas and pet collars."),
    ("019", "Building materials", "Wood, concrete, glass, tile and other non-metal building materials."),
    ("020", "Furniture", "Furniture, mirrors, frames, pillows and storage containers."),
    ("021", "Kitchen & housewares", "Cookware, dishes, cups, brushes, sponges and garden tools like watering cans."),
    ("022", "Rope & canvas", "Rope, tents, tarps, netting and raw textile fibers."),
    ("023", "Yarn & thread", "Yarn and thread for textiles and crafts."),
    ("024", "Textiles", "Fabric, bedding, towels, blankets and curtains."),
    ("025", "Clothing", "Clothing, shoes, hats and socks."),
    ("026", "Sewing notions", "Buttons, zippers, ribbons, patches, wigs and hair accessories."),
    ("027", "Rugs & flooring", "Rugs, carpets, mats, wallpaper and yoga mats."),
    ("028", "Toys & sports gear", "Toys, games, video game controllers, gym and sports equipment."),
    ("029", "Meat, dairy & prepared food", "Meat, fish, dairy, eggs, jams, nut butters, soups and dried fruit."),
    ("030", "Coffee, bakery & snacks", "Coffee, tea, bread, pastries, candy, sauces, spices, rice and pasta."),
    ("031", "Fresh produce & plants", "Fresh fruit and vegetables, seeds, flowers, live animals and pet food."),
    ("032", "Beer & soft drinks", "Beer, water, juice, soda, energy drinks and syrups."),
    ("033", "Wine & spirits", "Wine, liquor, cocktails and other alcohol except beer."),
    ("034", "Tobacco & cannabis accessories", "Tobacco, cigars, lighters, rolling papers, pipes and vapes."),
    ("035", "Business & advertising", "Stores and online stores, marketing, consulting, bookkeeping, hiring and office help."),
    ("036", "Finance, insurance & real estate", "Banking, lending, credit, insurance, investing and real estate services."),
    ("037", "Construction & repair", "Building, roofing, plumbing, cleaning, car repair and installation."),
    ("038", "Telecom", "Phone and internet service, streaming, broadcasting and messaging."),
    ("039", "Travel & delivery", "Delivery, moving, storage, trucking, rides, junk hauling and travel booking."),
    ("040", "Manufacturing services", "Custom printing, sewing, metalwork, recycling and food processing for others."),
    ("041", "Education & entertainment", "Courses, coaching, videos, podcasts, music, gyms, events and publishing."),
    ("042", "Tech & software services", "Software as a service, web and app design, IT help, hosting and research."),
    ("043", "Restaurants & lodging", "Restaurants, cafes, bars, catering, food trucks, hotels and day care."),
    ("044", "Health & beauty services", "Doctors, dentists, therapy, salons, spas, vets, grooming and landscaping."),
    ("045", "Legal & personal services", "Legal help, security, dating, funerals, wedding ceremonies and pet sitting."),
]
CLASS_NAME = {c: n for c, n, _ in CLASSES}

# ---------------------------------------------------------------- industries
# id, name, the classes a business like this most often needs (the check takes six at most), examples.
INDUSTRIES = [
    ("software", "Apps and software", ["009", "042"], "Mobile apps, online software, AI tools, web design"),
    ("store", "Online or retail store", ["035"], "Online shops, boutiques, resellers, marketplaces"),
    ("clothing", "Clothing and accessories", ["025", "018", "014", "035"], "Clothing brands, shoes, bags, jewelry"),
    ("food", "Packaged food and drinks", ["029", "030", "031", "032"], "Snacks, coffee, sauces, juice, baked goods"),
    ("restaurant", "Restaurants and catering", ["043", "030"], "Restaurants, cafes, food trucks, bars, catering"),
    ("beauty", "Beauty and personal care", ["003", "044"], "Skin care, hair care, salons, barbers, spas"),
    ("health", "Health and fitness", ["005", "010", "041", "044"], "Supplements, clinics, gyms, trainers, therapy"),
    ("home-services", "Home services and construction", ["037", "044"], "Cleaning, repair, remodeling, landscaping"),
    ("business", "Consulting, marketing and bookkeeping", ["035", "042"], "Agencies, consultants, bookkeepers, virtual help"),
    ("finance", "Finance, insurance and real estate", ["036", "035"], "Lenders, tax and credit services, agents, property"),
    ("education", "Education, media and events", ["041", "009", "016"], "Courses, coaching, podcasts, music, events"),
    ("delivery", "Delivery, moving and travel", ["039"], "Couriers, movers, junk removal, trucking, travel"),
    ("home-goods", "Home goods and furniture", ["011", "020", "021", "024", "027"], "Furniture, kitchenware, bedding, lamps, rugs"),
    ("toys", "Toys, games and sports", ["028", "009", "041"], "Toys, board games, video games, sports gear"),
    ("pets", "Pets", ["018", "028", "031", "044"], "Pet food, toys, leashes, grooming, vets"),
    ("auto", "Cars and auto care", ["012", "037"], "Parts, repair shops, detailing, vehicle brands"),
    ("personal", "Legal, security and personal services", ["045"], "Legal help, security, weddings, pet sitting"),
]

# ---------------------------------------------------------------- states
# "live" = NameSift asks the state's open business list during a check. On Dec 29, 2026
# NY, CO, OR, PA and TX answered on the live site; Connecticut was asked and didn't.
STATE_LIMITS = {
    "NY": "Lists active companies only, so closed ones don't show.",
    "OR": "Lists active businesses only, so closed ones don't show.",
    "CO": "Lists active and closed businesses.",
    "PA": "Lists active and closed businesses.",
    "CT": "Lists active and closed businesses. It doesn't always answer, and then the result says so.",
    "TX": "Uses the state's list of companies that file franchise tax. Sole owners and DBA names aren't on it.",
}


def states():
    out = []
    for code, r in sorted(REGISTRIES.items(), key=lambda kv: kv[1]["name"]):
        live = code in DATASETS
        out.append({"code": code, "name": r["name"], "portal": r["portal"].replace(" — ", ": "), "url": r["url"], "live": live,
                    "note": STATE_LIMITS[code] if live else ""})
    return out


# ---------------------------------------------------------------- guides
USPTO_STRONG = ("USPTO: strong trademarks", "https://www.uspto.gov/trademarks/basics/strong-trademarks")
USPTO_CONFUSION = ("USPTO: likelihood of confusion", "https://www.uspto.gov/trademarks/search/likelihood-confusion")
USPTO_WHAT = ("USPTO: what is a trademark", "https://www.uspto.gov/trademarks/basics/what-trademark")
SBA_NAME = ("SBA: choose your business name", "https://legacy.sba.gov/business-guide/launch-your-business/choose-your-business-name")

# Blocks: ("p", text) ("h", heading) ("ul", [items]) ("ol", [items]). Text is plain; no HTML.
GUIDES = [
    {
        "slug": "read-your-result", "topic": "Results", "title": "How to read your result",
        "summary": "What Preliminary pass, Hold and Reject mean, and what a question mark is telling you.",
        "blocks": [
            ("p", "Every check ends in one of three calls. Each one tells you what to do next, not whether you own the name."),
            ("h", "The three calls"),
            ("ul", ["Preliminary pass: no live trademark uses this exact name in the places that answered. Keep going, and confirm before you spend.",
                    "Hold: something close is out there. It could be a similar trademark, a name in use at the .com, or a source that didn't answer.",
                    "Reject: a live trademark already uses this exact name. If you picked an industry, it's in one of the classes your industry uses."]),
            ("h", "The marks beside each check"),
            ("ul", ["A check mark means nothing turned up in the places we could look.",
                    "An exclamation point means something close turned up. Open it and compare.",
                    "An X means the name is in use there.",
                    "A question mark means the source didn't answer or can't be checked automatically. We never turn that green."]),
            ("h", "Why your industry changes the call"),
            ("p", "Trademarks protect a name for certain kinds of goods and services. The same name can live in two fields that have nothing to do with each other. When you pick your industry, an exact match inside your field counts as Reject, and one outside it counts as Hold."),
            ("h", "What a check can't see"),
            ("ul", ["Businesses that use a name without registering it anywhere.",
                    "Applications so new that the USPTO search doesn't show them yet.",
                    "Logos, colors and slogans. NameSift checks names."]),
        ],
        "links": [("See a full sample report", "/sample-report"), ("How NameSift checks", "/how-it-works")], "sources": [USPTO_CONFUSION],
    },
    {
        "slug": "pick-a-strong-name", "topic": "Picking a name", "title": "How to pick a strong name",
        "summary": "Made-up words beat plain descriptions. Here's the scale the USPTO uses, with examples.",
        "blocks": [
            ("p", "Some names are easy to protect and some can hardly be protected at all. The USPTO sorts them by how much the name describes what you sell."),
            ("h", "Strong names"),
            ("ul", ["Made-up words, like Exxon for fuel or Pepsi for soft drinks. They mean nothing except your brand.",
                    "Real words with no link to the product, like Apple for computers.",
                    "Hints, like Coppertone for sun-tanning products. They suggest something without saying it."]),
            ("h", "Weak names"),
            ("ul", ["Descriptions, like Creamy for yogurt. They're hard to register, because every seller needs the word.",
                    "The plain name of the thing, like Bagel Shop for a bagel shop. That can't be a trademark at all."]),
            ("h", "Quick tests before you check a name"),
            ("ul", ["Say it out loud. Would someone spell it right after hearing it once?",
                    "Take out the plain words like Solutions, Group or Services. Is anything left that's yours?",
                    "Ask whether a competitor could fairly use the same word to describe what they sell. If so, it's weak.",
                    "Come up with five to ten ideas, not one. First ideas are often taken."]),
        ],
        "links": [("Check a name", "/"), ("What to do when a name is taken", "/guides/when-a-name-is-taken")], "sources": [USPTO_STRONG],
    },
    {
        "slug": "when-two-names-clash", "topic": "Trademarks", "title": "When do two names clash?",
        "summary": "A name doesn't have to be spelled the same to cause trouble. Two things decide it.",
        "blocks": [
            ("p", "The USPTO asks two questions. Are the names alike? Are the goods or services related? A problem usually needs a yes to both."),
            ("h", "Names can be alike without matching"),
            ("ul", ["They sound the same: T. Markey and Tee Marquee.",
                    "They look the same in a different font or style.",
                    "They leave the same impression, like the same main word or design with something small added."]),
            ("h", "The fields can be related without matching"),
            ("ul", ["T-shirts and hats.", "Banking and mortgage lending.", "Clothing, and an online store that sells clothing."]),
            ("p", "Goods count as related when the same people buy them, they're used together, or one company often makes both."),
            ("h", "Same name, no clash"),
            ("p", "Dove soap and Dove ice cream bars are both registered, and so are Delta faucets and Delta air travel. Shoppers don't expect one company behind both."),
            ("h", "How NameSift helps"),
            ("p", "Every check looks for the exact name, for close spellings and sounds, and for your main word on its own. Pick your industry and matches in your field stand out. Pro also runs sound-alike and plural spellings through the USPTO."),
        ],
        "links": [("Find your industry", "/industries"), ("Compare plans", "/pricing")], "sources": [USPTO_CONFUSION],
    },
    {
        "slug": "when-a-name-is-taken", "topic": "Results", "title": "What to do when a name is taken",
        "summary": "A Hold or a Reject isn't the end. Look at the match, then change the part that matters.",
        "blocks": [
            ("h", "First, look at the match"),
            ("ol", ["Open the USPTO record from your report and read what the mark covers.",
                    "Compare it with what you sell and who buys it. Related fields are the real risk.",
                    "Check that the mark is live. Old marks show in their own list and matter less."]),
            ("h", "Then change what matters"),
            ("ul", ["Change the main word, not the ending. Adding Group, Pro or Hub to someone's name rarely fixes a clash.",
                    "Join two words that don't usually go together, or make up a new one.",
                    "Swap a word that describes the product for one that hints at it.",
                    "Say the new one next to the old one. If they sound alike, keep going."]),
            ("h", "If you love it and it's only the website"),
            ("p", "A taken .com doesn't mean the name is protected, and an open one doesn't mean it's free to use. Many businesses add a word to the web address and keep the name. Clear the trademark question first."),
            ("h", "Keep track"),
            ("p", "Names that come back Hold or Reject go to your Ruled out list with the reasons, so you don't spend a check on them twice."),
        ],
        "links": [("Your ruled out names", "/rejected"), ("How to pick a strong name", "/guides/pick-a-strong-name")], "sources": [USPTO_CONFUSION],
    },
    {
        "slug": "llc-domain-trademark", "topic": "Basics", "title": "LLC name, DBA, domain, trademark: what's the difference?",
        "summary": "Four different records. Having one doesn't give you the others.",
        "blocks": [
            ("ul", ["LLC or company name: the legal name you register with a state. It keeps others from registering the same name there, and that's about it.",
                    "DBA: a public name you file so you can do business under something other than your legal name. It doesn't protect the name by itself.",
                    "Domain: your address on the web. Whoever registers it first holds it. It doesn't have to match your company name.",
                    "Trademark: protects your brand for the goods and services you sell. Federal registration covers the whole country."]),
            ("h", "Why people get caught"),
            ("p", "A state can approve your LLC while someone in another state holds the trademark. The state checks its own list, not the USPTO. That's why NameSift looks at both."),
            ("h", "Rights without registering"),
            ("p", "You start building trademark rights by using a name to sell, but only in the area where you do business. Someone can have those rights without showing up in any search, so look the name up on the web too."),
            ("h", "Naming rules by state"),
            ("p", "Each state has its own rules for company names, like which words you can't use and how you must end it. Check your state's site before you file."),
        ],
        "links": [("Find your state's search", "/states"), ("Steps before you launch", "/guides/before-you-launch")], "sources": [SBA_NAME, USPTO_WHAT],
    },
    {
        "slug": "trademark-classes", "topic": "Trademarks", "title": "Trademark classes in plain English",
        "summary": "All goods and services are sorted into 45 classes. You only need the ones you sell in.",
        "blocks": [
            ("p", "When someone registers a trademark, they list what they sell. Those goods and services fall into 45 numbered classes. Classes 1 to 34 are goods, and 35 to 45 are services."),
            ("h", "Most businesses need one to three"),
            ("ul", ["A clothing brand with its own shop: 25 for the clothes, 35 for the store.",
                    "An app people pay for each month: 42 for the online software, and 9 if they download it.",
                    "A restaurant that also sells its sauce in stores: 43 for the restaurant, 30 for the sauce."]),
            ("h", "Think a step ahead"),
            ("p", "Check the classes you'll sell in next year as well as today. A name that's open for a podcast may be taken for the merch."),
            ("h", "How to use this in NameSift"),
            ("p", "Pick your industry on the Check screen and we'll use the classes that fit it. You can set it once in Settings. Every check still searches all 45, so you'll see matches everywhere."),
        ],
        "links": [("See all 45 classes", "/industries"), ("Set your industry", "/settings")], "sources": [USPTO_WHAT],
    },
    {
        "slug": "before-you-launch", "topic": "Basics", "title": "7 steps before you launch a name",
        "summary": "The order that saves money: look, claim, confirm, then print.",
        "blocks": [
            ("ol", ["Check the name in NameSift with your industry and every state you'll work in.",
                    "Open each question mark in the report and look it up yourself. The links are there.",
                    "Search the web for the name plus what you sell. Look for businesses that never registered it.",
                    "Register the web address you want before you tell people the name.",
                    "Claim the same handle on the social sites you'll use, even if you won't post yet.",
                    "Talk to a trademark attorney before you file, sign a lease or print anything.",
                    "File with your state, and apply for the trademark if the attorney says it fits."]),
            ("h", "Do the cheap steps first"),
            ("p", "Signs, packaging and ads are the expensive part of a name change. The first five steps cost little next to that."),
        ],
        "links": [("Check a name", "/"), ("Find your state's search", "/states")], "sources": [SBA_NAME],
    },
]

# ---------------------------------------------------------------- help
HELP = [
    ("Checks", [
        ("What does one check look at?", "Live USPTO trademarks in all 45 classes, five website addresses (.com, .co, .ai, .app and .io), social handles, the Apple App Store, and the business registries for the states you pick."),
        ("Why does it say couldn't check?", "The source didn't answer, or it hides the answer from automatic checks. Instagram, TikTok and X do that. We show a question mark instead of guessing, and give you a link when there is one."),
        ("Do I have to pick an industry?", "No. Without one, any live trademark with your exact name counts as Reject. With one, matches in your field count more than matches in a field you'll never sell in."),
        ("Does running the same name again use a check?", "Yes. If the name is on your Ruled out list, we show you why it failed before you spend one."),
        ("Is a pass legal clearance?", "No. It's a first screen. Have a trademark attorney confirm before you file, sign or print."),
    ]),
    ("Plans and billing", [
        ("What does each plan cost?", "Free is $0, with no sign-up. Starter is $7.99 a month, or $79.90 a year, which works out to about $6.66 a month. Pro is $14.99 a month, or $149.90 a year, about $12.49 a month. Paying yearly gives you 2 months free. Prices are in US dollars."),
        ("What do I get for the money?", "Free covers 20 checks a month. Starter covers 50, so each check comes to about 16 cents, and it checks registered companies, saves full reports to your Library, makes PDFs, keeps up to 200 ruled out names and holds 2 brand projects. Pro has no monthly cap, holds 5 brand projects, and also looks for sound-alike and plural spellings and names used on code sites."),
        ("How many checks do I get?", "Free gives you 20 a month. Starter gives you 50. Pro has no monthly cap. The count starts over on the first of each month."),
        ("What does fair use mean on Pro?", "Check as many names as you're really weighing, for your own business or your clients. It doesn't cover automated bulk runs or reselling results. Every plan also has a short limit on checks per minute, so the site stays fast for everyone."),
        ("What is the $29 Full report?", "One deep screen of a single name, paid once. It includes one free re-run of the same name within 7 days."),
        ("How do I cancel?", "Write to support from the email you paid with. Your plan stays on until the end of the time you paid for."),
        ("Can I get a refund?", "Yes, in full, if you ask within 7 days of a charge."),
        ("I paid, but my plan isn't on.", "Open Account on the device you paid from. For another phone or computer, use Restore a purchase."),
    ]),
    ("Your data", [
        ("Where are my saved names?", "On this device. NameSift's servers don't keep the names you check or save."),
        ("Will I see them on another device?", "No. A plan can move to another device, but the saved names stay where you saved them."),
        ("How do I delete everything?", "Open Settings and look under Saved on this device. You can delete your Library, your Ruled out list, or both."),
    ]),
]

# ---------------------------------------------------------------- what's new (true ship dates)
NEWS = [
    ("December 29, 2026", "Tap a name on Ruled out and its saved report opens."),
    ("December 27, 2026", "The $29 Full report went on sale, Starter and Pro got deeper checks, and the Android app was rebuilt for phones."),
    ("December 25, 2026", "Checks read far more trademarks per name, and names you rule out are kept with the reasons."),
    ("December 24, 2026", "Texas business records and Apple App Store names joined the check."),
]

# Sources: what a check asks, what it can say, what it can't. (name, how, tells you, can't tell you)
SOURCES = [
    ("USPTO trademarks", "Checked for you", "Live marks with your name in all 45 classes, close spellings, and your main word on its own.", "Names used without registering, and very new applications."),
    ("Website addresses", "Checked for you", "Whether a site answers at .com, .co, .ai, .app and .io.", "An address that's registered but has no site. Confirm at a registrar."),
    ("Social handles", "Partly checked", "YouTube and LinkedIn company pages, and Facebook when it answers.", "Instagram, TikTok and X hide the answer, so search those in the app."),
    ("State registries", "Partly checked", "New York, Colorado, Oregon, Pennsylvania, Texas and Connecticut have open lists we ask.", "The other states don't allow it. You get each one's official search."),
    ("App stores", "Partly checked", "Apple App Store apps with your exact name.", "Google Play. The report gives you a one-tap search."),
]


def _sample():
    """A made-up report, in the exact shape /api/check returns. Every name in it is invented."""
    def mark(word, kind, codes, target):
        return {"wordmark": word, "kind": kind, "class_codes": codes, "in_target": target, "serial": "", "alive": True}
    hit = {"030": (0, 1), "043": (0, 1), "021": (1, 0)}
    return {
        "name": "Northfield Roasters", "compact": "northfieldroasters", "verdict": "caution", "sample": True,
        "checked_at": "2026-12-29T15:00:00+00:00", "duration_seconds": 6.2,
        "reasons": ["2 similar live mark(s) in your classes.", "northfieldroasters.com is in use."],
        "uspto": {
            "status": "ok", "target_classes": ["030", "043"], "history": [], "key_words": [],
            "matches": [mark("NORTHFIELD ROASTERS", "exact", ["021"], False), mark("NORTHFIELD ROASTING CO.", "similar", ["030"], True), mark("NORTH FIELD CAFE", "similar", ["043"], True)],
            "match_counts": {"exact": 1, "similar": 2, "kept": 3},
            "coverage": {"complete": True, "read": 3, "total": 3, "spellings": ["Northfield Roasters"]},
            "classes": [{"code": c, "exact": hit.get(c, (0, 0))[0], "similar": hit.get(c, (0, 0))[1],
                         "state": "exact" if hit.get(c, (0, 0))[0] else ("similar" if hit.get(c, (0, 0))[1] else "none")} for c, _, _ in CLASSES],
        },
        "domain": {"tlds": {"com": "taken", "co": "available", "ai": "available", "app": "available", "io": "available"}},
        "state": {"status": "mixed", "states": {
            "NY": {"name": "New York", "check": "live", "exact": False, "found": False, "evidence": None, "reason": "Dataset lists ACTIVE entities only; inactive or dissolved names are not covered.", "manual_url": REGISTRIES["NY"]["url"]},
            "NC": {"name": "North Carolina", "check": "manual", "exact": False, "found": None, "evidence": None, "reason": "", "manual_url": REGISTRIES["NC"]["url"]}}},
        "social": {"platforms": {
            "YouTube": {"northfieldroasters": "free", "northfieldroastershq": "free"},
            "LinkedIn (company)": {"northfieldroasters": "taken", "northfieldroastershq": "free"},
            "Instagram": {"northfieldroasters": "unknown"}, "TikTok": {"northfieldroasters": "unknown"}, "X": {"northfieldroasters": "unknown"}}},
        "apps": {"apple": {"status": "open", "matches": []}},
        "disclaimer": "This is a made-up example. The business and the trademarks in it are invented to show you what a report looks like.",
    }


SAMPLE = _sample()


def as_json(pages=()):
    """Everything the browser and the Android app read at run time."""
    return {
        "industries": [{"id": i, "name": n, "classes": c, "examples": e} for i, n, c, e in INDUSTRIES],
        "classes": [{"code": c, "name": n, "covers": d} for c, n, d in CLASSES],
        "states": states(),
        "guides": [{"slug": g["slug"], "topic": g["topic"], "title": g["title"], "summary": g["summary"],
                    "blocks": [{"t": t, "text": v} if isinstance(v, str) else {"t": t, "items": v} for t, v in g["blocks"]],
                    "links": [{"label": a, "path": b} for a, b in g["links"]], "sources": [{"label": a, "url": b} for a, b in g["sources"]]} for g in GUIDES],
        "help": [{"group": g, "items": [{"q": q, "a": a} for q, a in qs]} for g, qs in HELP],
        "sources": [{"name": n, "how": h, "tells": t, "cant": c} for n, h, t, c in SOURCES],
        "sample": SAMPLE,
        "pages": list(pages),
    }
