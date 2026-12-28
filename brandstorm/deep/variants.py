"""Spelling variants a Full Report (and Pro's deep layer) screens.

Trademark confusion isn't limited to the exact spelling. An examiner or a
competitor looks at spacing, case, plurals, sound-alike spellings and the
word a compound name leans on. This builds that checklist deterministically
(no AI), each variant with the reason it's on the list, so the report can
show what was screened and what wasn't.
"""

from __future__ import annotations

import re

from ..clearance.uspto import key_words, query_variants

# Swaps that sound the same or near it in English brand names.
# Each pattern is a regex on the squashed name and its sound-alike.
SOUND_SWAPS = [
    (r"ph", "f"), (r"f", "ph"), (r"ck", "k"), (r"(?<!c)k", "c"), (r"c(?![kehiy])", "k"),
    (r"qu", "kw"), (r"x", "ks"), (r"z", "s"), (r"s", "z"), (r"y", "i"), (r"i$", "y"),
    (r"ee", "ea"), (r"oo", "u"), (r"ight", "ite"), (r"tion", "shun"),
]


def _squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _collapse_doubles(word: str) -> str:
    return re.sub(r"([a-z])\1+", r"\1", word)


def checklist(name: str, limit: int = 10) -> list[dict]:
    """[{"variant", "why", "kind"}] in priority order, de-duplicated by
    squashed spelling, the typed name itself excluded. kind is one of
    spacing, plural, sound, double, main_word."""
    name = (name or "").strip()
    base = _squash(name)
    seen = {base}
    out: list[dict] = []

    def add(variant: str, why: str, kind: str):
        sq = _squash(variant)
        if len(sq) < 3 or sq in seen:
            return
        seen.add(sq)
        out.append({"variant": variant, "why": why, "kind": kind})

    for v in query_variants(name)[1:]:
        add(v, "Same name, different spacing", "spacing")
    words = name.split()
    if len(words) > 1:  # (a camelCase split is already in query_variants)
        add("".join(words), "Same name, no spaces", "spacing")
        add("-".join(words), "Same name, hyphenated", "spacing")
    # Plural and singular.
    if base.endswith("s") and len(base) > 4:
        add(name[:-1], "Singular form", "plural")
    else:
        add(name + ("es" if re.search(r"(x|s|ch|sh|z)$", base) else "s"), "Plural form", "plural")
    # Sound-alike spellings: one swap at a time, on the squashed name.
    for pat, b in SOUND_SWAPS:
        m = re.search(pat, base)
        if m:
            add(base[:m.start()] + b + base[m.end():], f"Sounds alike ({b} in place of {m.group(0)})", "sound")
    collapsed = _collapse_doubles(base)
    if collapsed != base:
        add(collapsed, "Double letters dropped", "double")
    # The word a compound name leans on ("Hermes" in "Hermes Organizer").
    for w in key_words(name):
        add(w, "Main word on its own", "main_word")
    # Keep main words near the front: they matter most.
    order = {"spacing": 0, "main_word": 1, "plural": 2, "sound": 3, "double": 4}
    out.sort(key=lambda v: order[v["kind"]])
    return out[:limit]
