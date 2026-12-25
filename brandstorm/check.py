"""v0.4 — check ONE name the user already has (the web app's main mode).

BrandStorm's original flow storms 50–100 names from a brief and clears
each. People with a name already in mind (a rename, a new LLC, a
product) need the reverse: type the name, pick the trademark classes and
states that matter, and see every tier at once. This module runs the
same four tiers for one name:

- Tier 1 domains (DNS-over-HTTPS, or GoDaddy when keyed)
- Tier 2 USPTO live marks in EVERY class, with the user's classes flagged
- Tier 3 states: keyless open-data registries where a state publishes
  one (NY, CO, OR, CT, PA, TX), manual portal links everywhere else
- Tier 4 social handles
- Apple App Store by the keyless iTunes Search API (Google Play: manual link)

Results are information to help a decision, never a legal clearance:
the verdict text and the ``disclaimer`` field say so on every result.
Nothing here registers, reserves or files anything.
"""

from __future__ import annotations

import datetime as _dt
from concurrent.futures import ThreadPoolExecutor

from .clearance import apps as _apps
from .clearance import domain as _domain
from .clearance import social as _social
from .clearance import state as _state
from .clearance import uspto as _uspto
from .generator import compact
from .regions import resolve_states

DISCLAIMER = (
    "BrandStorm results are information from public sources, checked at the time "
    "shown. They are not legal advice or a trademark clearance opinion. Talk to a "
    "trademark attorney before you file, rename or launch."
)

WEB_TLDS = ["com", "co", "ai", "app", "io"]

CLEAR = "clear"
CAUTION = "caution"
CONFLICT = "conflict"


def tsdr_link(serial) -> str | None:
    digits = "".join(ch for ch in str(serial or "") if ch.isdigit())
    if not digits:
        return None
    return f"https://tsdr.uspto.gov/#caseNumber={digits}&caseType=SERIAL_NO&searchType=statusSearch"


def handles_for(name: str) -> list[str]:
    c = compact(name)
    return [c, f"{c}hq", f"get{c}"]


def verdict(result: dict) -> tuple[str, list[str]]:
    """(level, reasons). conflict: exact live mark in a class the user
    picked. caution: anything else worth a look. clear: nothing found
    in the tiers that answered (with the tiers that didn't listed)."""
    reasons: list[str] = []
    level = CLEAR
    us = result.get("uspto", {})
    matches = us.get("matches") or []
    targets = us.get("target_classes") or []

    def bump(new: str):
        nonlocal level
        order = {CLEAR: 0, CAUTION: 1, CONFLICT: 2}
        if order[new] > order[level]:
            level = new

    exact_target = [m for m in matches if m["kind"] == "exact" and m.get("in_target")]
    exact_other = [m for m in matches if m["kind"] == "exact" and not m.get("in_target")]
    similar_target = [m for m in matches if m["kind"] != "exact" and m.get("in_target")]
    if exact_target:
        bump(CONFLICT)
        m = exact_target[0]
        reasons.append(f"Live USPTO mark {m['wordmark']} (serial {m['serial']}) is in your class "
                       f"{', '.join(m.get('class_codes') or [])}.")
    if exact_other:
        bump(CONFLICT if not targets else CAUTION)
        m = exact_other[0]
        codes = [str(int(c)) for c in (m.get("class_codes") or []) if str(c).isdigit()]
        where = ("classes " + ", ".join(codes[:-1]) + " and " + codes[-1] if len(codes) > 1
                 else ("class " + codes[0] if codes else "an unlisted class"))
        if targets:
            reasons.append(f"Live USPTO mark {m['wordmark']} (serial {m['serial']}) exists in {where}. "
                           "Check whether its services overlap yours.")
        else:
            n = (us.get("match_counts") or {}).get("exact") or len(exact_other)
            n_cls = len([c for c in (us.get("classes") or []) if c.get("exact")]) or len(
                {c for x in exact_other for c in (x.get("class_codes") or [])})
            if n > 1:
                reasons.append(f"{n} live USPTO marks use this exact name, across {n_cls} class"
                               f"{'es' if n_cls != 1 else ''} (for example {m['wordmark']}, serial {m['serial']}, "
                               f"{where}). Compare what they cover with what you sell.")
            else:
                reasons.append(f"Live USPTO mark {m['wordmark']} (serial {m['serial']}) exists in {where}. "
                               "Compare what it covers with what you sell.")
    if similar_target:
        bump(CAUTION)
        reasons.append(f"{len(similar_target)} similar live mark(s) in your classes.")
    for kw in us.get("key_words") or []:
        word = kw["word"].upper()
        if kw.get("status") == "unknown":
            bump(CAUTION)
            reasons.append(f"The trademark search for the word {word} on its own didn't answer.")
        elif kw.get("count"):
            bump(CAUTION)
            in_t = [m for m in kw["marks"] if m.get("in_target")]
            classes = sorted({c for m in kw["marks"] for c in (m.get("class_codes") or [])})
            more = "+" if kw.get("capped") else ""
            where = (f" {len(in_t)} of them in your classes." if in_t else
                     f" Classes: {', '.join(classes[:8])}{'…' if len(classes) > 8 else ''}.")
            reasons.append(f"The word {word} on its own has {kw['count']}{more} live USPTO "
                           f"mark(s).{where} A name built on it can still conflict.")
    cov = us.get("coverage") or {}
    if us.get("status") == "ok" and cov and cov.get("complete") is False and not (exact_target or exact_other):
        bump(CAUTION)
        reasons.append(f"USPTO has {cov.get('total')} live marks containing this name. BrandStorm read the "
                       f"{cov.get('read')} closest and found no exact match, but not every class was fully read.")
    if us.get("status") == "unknown":
        bump(CAUTION)
        reasons.append("USPTO search didn't answer, so trademarks weren't checked.")

    com = (result.get("domain") or {}).get("tlds", {}).get("com")
    if com == "taken":
        bump(CAUTION)
        reasons.append(f"{compact(result['name'])}.com is in use.")
    elif com == "unknown":
        reasons.append(".com check didn't answer.")

    for code, entry in ((result.get("state") or {}).get("states") or {}).items():
        if entry.get("check") == "live" and entry.get("exact"):
            bump(CAUTION)
            ent = (entry.get("evidence") or [{}])[0].get("entity") or result["name"]
            reasons.append(f"{code} registry has an entity named {ent}.")
    apple = ((result.get("apps") or {}).get("apple") or {})
    if apple.get("status") == "taken" and apple.get("matches"):
        bump(CAUTION)
        a = apple["matches"][0]
        by = f" by {a['seller'].rstrip('.')}" if a.get("seller") else ""
        reasons.append(f"An App Store app is already named {a['name']}{by}.")
    handle = compact(result.get("name") or "")
    taken_on = [p for p, hs in ((result.get("social") or {}).get("platforms") or {}).items()
                if isinstance(hs, dict) and hs.get(handle) == "taken"]
    if taken_on:
        # Handles don't change the verdict (anyone can hold a handle), but say so.
        reasons.append(f"@{handle} is already taken on {', '.join(taken_on)}.")
    for m in (us.get("history") or [])[:2]:
        reasons.append(f"Past mark {m['wordmark']} (serial {m['serial']}, class "
                       f"{', '.join(m.get('class_codes') or []) or '?'}) is no longer live: "
                       f"{(m.get('status') or 'dead').lower()}.")
    if not reasons:
        reasons.append("Nothing found in the checks that answered.")
    return level, reasons


def check_name(name: str, classes: list[str] | None = None, states: list[str] | None = None,
               geographic_scope: str | None = None, tlds: list[str] | None = None,
               social: bool = True) -> dict:
    name = (name or "").strip()
    if not name:
        raise ValueError("name is required")
    started = _dt.datetime.now(_dt.timezone.utc)
    resolved, source, matched, dropped = resolve_states(geographic_scope, states)
    tlds = tlds or WEB_TLDS
    c = compact(name)
    with ThreadPoolExecutor(max_workers=5) as pool:
        f_dom = pool.submit(_domain.check_domain, c, tlds)
        f_us = pool.submit(_uspto.check_uspto_all, name, classes or [])
        f_st = pool.submit(_state.check_state, name, resolved, False, True)
        f_so = pool.submit(_social.check_social, c, name, handles_for(name)) if social else None
        f_ap = pool.submit(_apps.check_apps, name)
        result = {
            "name": name,
            "compact": c,
            "domain": f_dom.result(),
            "uspto": f_us.result(),
            "state": f_st.result(),
            "social": f_so.result() if f_so else {"status": "skipped"},
            "apps": f_ap.result(),
        }
    kw_marks = [m for kw in (result["uspto"].get("key_words") or []) for m in kw.get("marks", [])]
    for m in (result["uspto"].get("matches") or []) + (result["uspto"].get("history") or []) + kw_marks:
        m["tsdr_url"] = tsdr_link(m.get("serial"))
    level, reasons = verdict(result)
    ended = _dt.datetime.now(_dt.timezone.utc)
    result.update({
        "verdict": level,
        "reasons": reasons,
        "disclaimer": DISCLAIMER,
        "geography": {"states": resolved, "source": source, "matched": matched, "dropped": dropped},
        "national_note": ("There is no single national business-name registry in the US. "
                          "Federal trademarks (USPTO) are the national check; entity names "
                          "are registered state by state."),
        "checked_at": started.isoformat(),
        "duration_seconds": round((ended - started).total_seconds(), 1),
    })
    return result
