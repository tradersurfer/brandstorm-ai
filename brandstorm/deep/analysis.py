"""Full Report analysis: name strength, confusion risk and the verdict.

All rule-based and explainable. Every risk points at the finding it came
from (with its source link), so nothing in the verdict is invented. These
are screening estimates, not a legal opinion: the report says so.
"""

from __future__ import annotations

import difflib
import re

from ..clearance.uspto import GENERIC_WORDS
from ..phonetics import soundex
from .sources import norm

GREEN, YELLOW, RED = "green", "yellow", "red"

# Words that describe what a business does. A name made only of these is
# hard to own as a trademark.
DESCRIPTIVE = GENERIC_WORDS | {
    "name", "names", "brand", "check", "search", "finder", "find", "fast", "quick", "smart",
    "easy", "simple", "best", "top", "pro", "premium", "quality", "local", "city", "home",
    "health", "fitness", "food", "coffee", "pizza", "law", "legal", "tax", "money", "pay",
    "bank", "finance", "credit", "insurance", "realty", "homes", "care", "clean", "cleaning",
    "auto", "car", "repair", "build", "builders", "construction", "photo", "video", "music",
    "travel", "events", "learning", "academy", "school", "kids", "pet", "pets", "beauty",
    "hair", "nails", "spa", "yoga", "data", "code", "dev", "web", "net", "online", "mobile",
}


def _words(name: str) -> list[str]:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name or "")
    return [w for w in re.split(r"[^a-z0-9]+", spaced.lower()) if w]


def strength(name: str, uspto: dict | None = None) -> dict:
    """{"level": strong|medium|weak, "summary", "points": [...]}."""
    words = _words(name)
    desc = [w for w in words if w in DESCRIPTIVE]
    distinct = [w for w in words if w not in DESCRIPTIVE]
    points: list[str] = []
    if not words:
        return {"level": "weak", "summary": "No letters to judge.", "points": []}
    if not distinct:
        level = "weak"
        summary = "Every word describes the business, so the name is hard to own as a trademark."
    elif desc:
        level = "medium"
        summary = (f"The distinctive part is {', '.join(w.upper() for w in distinct)}. "
                   f"{', '.join(w.upper() for w in desc)} describes what you do and adds little protection.")
    else:
        level = "strong"
        summary = ("No common business words found, so the name is likely distinctive. "
                   "A made-up or unrelated word is the easiest kind to protect.")
    compact = norm(name)
    if len(compact) <= 4:
        points.append("Very short names sit near many other marks and abbreviations.")
    if len(compact) >= 18:
        points.append("Long names get shortened by customers, so check the short form too.")
    exact_n = ((uspto or {}).get("match_counts") or {}).get("exact") or 0
    if exact_n >= 10:
        points.append(f"{exact_n} live USPTO marks already use this exact name, a crowded field.")
        if level == "strong":
            level = "medium"
    for kw in (uspto or {}).get("key_words") or []:
        if kw.get("count", 0) >= 10:
            points.append(f"{kw['word'].upper()} on its own already has {kw['count']}"
                          f"{'+' if kw.get('capped') else ''} live USPTO marks, a crowded field.")
            if level == "strong":
                level = "medium"
    return {"level": level, "summary": summary, "points": points,
            "note": "Rule-based estimate of the trademark strength scale, not a legal opinion."}


def similar(a: str, b: str) -> float:
    """0..1 look-alike score on squashed spellings, with a sound-alike bonus."""
    x, y = norm(a), norm(b)
    if not x or not y:
        return 0.0
    if x == y:
        return 1.0
    r = difflib.SequenceMatcher(None, x, y).ratio()
    if soundex(x) == soundex(y):
        r = max(r, 0.8)
    return round(r, 2)


def _risk(points: int, title: str, why: str, source: str, url: str | None, group: str | None = None) -> dict:
    return {"points": points, "title": title, "why": why, "source": source, "url": url,
            "group": group or title}


def _collapse(rs: list[dict]) -> list[dict]:
    """One line per conflicting name: many live HERMES marks become one risk
    (the highest scored) that says how many more share the name."""
    best: dict[str, dict] = {}
    count: dict[str, int] = {}
    for r in rs:
        g = r["group"]
        count[g] = count.get(g, 0) + 1
        if g not in best or r["points"] > best[g]["points"]:
            best[g] = r
    out = []
    for g, r in best.items():
        r = dict(r)
        if count[g] > 1:
            n = count[g] - 1
            r["why"] += f" {n} more live record{'s use' if n > 1 else ' uses'} this name too."
            r["more"] = count[g] - 1
        out.append(r)
    return out


def risks(report: dict) -> list[dict]:
    """Every conflict worth weighing, scored. Highest first."""
    out: list[dict] = []
    base = report.get("base") or {}
    us = base.get("uspto") or {}
    targets = bool(us.get("target_classes"))
    for m in us.get("matches") or []:
        if not m.get("alive", True):
            continue
        cls = ", ".join(str(int(c)) for c in (m.get("class_codes") or []) if str(c).isdigit()) or "?"
        if m.get("kind") == "exact":
            pts = 100 if m.get("in_target") else (70 if not targets else 60)
            why = (f"Live mark with the exact name in {'your class' if m.get('in_target') else 'class'} {cls}.")
        else:
            pts = 55 if m.get("in_target") else 25
            why = f"Live mark spelled or sounding alike ({m.get('kind')}), class {cls}."
        out.append(_risk(pts, f"USPTO: {m.get('wordmark')} (serial {m.get('serial')})", why,
                         "USPTO", m.get("tsdr_url"), "uspto:" + norm(m.get("wordmark") or "")))
    for v in report.get("variants") or []:
        for m in v.get("exact_marks") or []:
            cls = ", ".join(str(int(c)) for c in (m.get("class_codes") or []) if str(c).isdigit()) or "?"
            pts = 80 if m.get("in_target") else 45
            out.append(_risk(pts, f"USPTO: {m.get('wordmark')} (serial {m.get('serial')})",
                             f"{v['why']}: live mark {m.get('wordmark')} in class {cls}.", "USPTO variants",
                             m.get("tsdr_url"), "uspto:" + norm(m.get("wordmark") or "")))
    for kw in us.get("key_words") or []:
        in_t = [m for m in kw.get("marks") or [] if m.get("in_target")]
        if in_t:
            m = in_t[0]
            out.append(_risk(40, f"USPTO: {m.get('wordmark')} (serial {m.get('serial')})",
                             f"Your main word {kw['word'].upper()} is a live mark in your class.",
                             "USPTO main word", m.get("tsdr_url"), "uspto:" + norm(m.get("wordmark") or "")))
    for code, entry in ((base.get("state") or {}).get("states") or {}).items():
        if entry.get("check") == "live" and entry.get("exact"):
            ev = (entry.get("evidence") or [{}])[0]
            out.append(_risk(55, f"{code} business registry: {ev.get('entity') or base.get('name')}",
                             "A registered business already uses this name in a state you picked.",
                             f"{code} registry", ev.get("url")))
    apple = ((base.get("apps") or {}).get("apple") or {})
    for a in (apple.get("matches") or [])[:2]:
        out.append(_risk(50, f"App Store: {a.get('name')}", "An app with this exact name is live.",
                         "Apple App Store", a.get("url")))
    weights = {"gleif": 55, "sec": 55, "wikipedia": 45, "web": 40, "github_account": 25,
               "github": 30, "npm": 30, "pypi": 30, "crates": 25, "wordpress": 35, "vscode": 30}
    for src in report.get("sources") or []:
        if src.get("status") != "ok":
            continue
        for h in src.get("hits") or []:
            if not h.get("exact"):
                continue
            if src["key"] == "gleif" and h.get("active") is False:
                continue
            pts = weights.get(src["key"], 25)
            if src["key"] == "github" and int(h.get("stars") or 0) >= 100:
                pts += 15
            out.append(_risk(pts, f"{src['label']}: {h.get('title')}",
                             "Already uses this exact name" + (f" ({h['detail']})." if h.get("detail") else "."),
                             src["label"], h.get("url")))
            break  # one risk per source is enough to rank it
    com = ((base.get("domain") or {}).get("tlds") or {}).get("com")
    if com == "taken":
        c = base.get("compact") or norm(base.get("name") or "")
        out.append(_risk(20, f"{c}.com is in use", "The .com has a live site or DNS records.",
                         "Domains", None))
    out = _collapse(out)
    out.sort(key=lambda r: -r["points"])
    return out


def unknowns(report: dict) -> list[str]:
    """What couldn't be checked. Each one keeps the verdict off green."""
    base = report.get("base") or {}
    out = []
    us = base.get("uspto") or {}
    if us.get("status") != "ok":
        out.append("USPTO trademarks")
    elif (us.get("coverage") or {}).get("complete") is False:
        out.append("Some USPTO classes (not every live mark could be read)")
    if ((base.get("domain") or {}).get("tlds") or {}).get("com") == "unknown":
        out.append(".com domain")
    for src in report.get("sources") or []:
        if src.get("status") == "unknown":
            out.append(src["label"])
    for v in report.get("variants") or []:
        if v.get("status") != "ok":
            out.append(f"USPTO for the variant {v['variant']}")
    return out


def verdict(report: dict) -> dict:
    """green | yellow | red, with the riskiest conflicts and what wasn't checked.

    red: a live exact USPTO mark in the user's class, a sound-alike live mark
    there, or the base check already says conflict. yellow: anything else
    worth a look, or any core check that didn't answer. green: only when
    every core check answered and nothing scored."""
    rs = risks(report)
    unk = unknowns(report)
    base_level = (report.get("base") or {}).get("verdict")
    top = rs[0]["points"] if rs else 0
    if base_level == "conflict" or top >= 80:
        level = RED
        summary = "Stop and rethink: a close conflict is already live."
    elif top >= 30 or base_level == "caution" or unk:
        level = YELLOW
        summary = ("Possible, with care: review the conflicts below before you commit."
                   if rs else "Nothing close was found, but some checks didn't answer, so this isn't a clear.")
    else:
        level = GREEN
        summary = "Nothing close was found in any check that answered. Have an attorney confirm before you file."
    return {"level": level, "summary": summary, "riskiest": rs[:3], "risk_count": len(rs),
            "not_checked": unk}
