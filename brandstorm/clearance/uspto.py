"""Tier 2 — USPTO trademark search: keyless companion API, or keyed TSDR.

KEYLESS (default, zero keys): the Trademark Search companion service
behind the official UI at tmsearch.uspto.gov. This is an UNOFFICIAL,
undocumented companion API — not a published USPTO developer API —
discovered via the UI's own configuration.json
(serviceUrlSearchElastic). It currently answers without an API key,
behind AWS WAF. Verified live 2026-11-11 from this VM:
  GET  https://tmsearch.uspto.gov/configuration.json
  POST https://tmsearch.uspto.gov/prod-stage-v1-0-0/tmsearch
       (Elasticsearch-style body; response envelope hits.totalValue / hits.hits[].source)

KEYED (BRANDSTORM_USPTO_KEY set): the official TSDR API verifies each
match the companion API found. Important, verified against USPTO's
docs (developer.uspto.gov TSDR API; spec at
data.uspto.gov/swagger/tsdr-swagger.yaml): TSDR has NO wordmark-search
endpoint — it is identifier-driven retrieval only. So the keyed path
is discovery via the companion API + verification by serial number:
  GET https://tsdrapi.uspto.gov/ts/cd/casestatus/sn{serial}/info
  Header: USPTO-API-KEY: {key}
  Header: Accept: application/json
  (Rate limits published by USPTO: 60 requests/key/minute peak,
  120 off-peak; key from account.uspto.gov/api-manager.)
On ANY TSDR error (auth failure, 4xx/5xx, timeout, unparseable body)
the whole tier reports "unknown" with the reason — the code NEVER
falls back to companion-only results and labels them "tsdr". Status:
implemented, needs a live key to verify (no key exists yet to test with).

The versioned companion path (prod-stage-v1-0-0) can change; the
client re-discovers it from configuration.json on each run and falls
back to the last known path. If WAF blocks us, the tier reports
"unknown" — never a fake clear.

Matching is done LOCALLY on returned hits:
- exact:    normalized wordmark == normalized candidate
- prefix:   one startswith the other (normalized)
- phonetic: Soundex(first token) equal but spelling differs
Only LIVE marks (alive=true) in the target Nice Class count.
"""

from __future__ import annotations

import json
import os
import re
import xml.etree.ElementTree as _ET

from ..keys import USPTO_KEY_ENV, uspto_key_present
from ..phonetics import soundex
from . import http_get, http_post_json

_CONFIG_URL = "https://tmsearch.uspto.gov/configuration.json"
_FALLBACK_BASE = "https://tmsearch.uspto.gov/prod-stage-v1-0-0/"
_SEARCH_PATH = "tmsearch"

# Official TSDR API (keyed verification by serial number only).
_TSDR_BASE = "https://tsdrapi.uspto.gov"
_TSDR_CASESTATUS = _TSDR_BASE + "/ts/cd/casestatus/sn{serial}/info"

_base_cache: str | None = None


def _discover_base() -> str:
    global _base_cache
    if _base_cache:
        return _base_cache
    status, body, _ = http_get(_CONFIG_URL, timeout=10.0)
    if status == 200:
        try:
            import json
            base = json.loads(body).get("serviceUrlSearchElastic")
            if base:
                _base_cache = base if base.endswith("/") else base + "/"
                return _base_cache
        except Exception:
            pass
    _base_cache = _FALLBACK_BASE
    return _base_cache


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _classify_hit(wordmark: str, candidate: str) -> str | None:
    """'exact' | 'prefix' | 'phonetic' | None for one live hit."""
    wm, cand = _norm(wordmark), _norm(candidate)
    if not wm or not cand:
        return None
    if wm == cand:
        return "exact"
    if wm.startswith(cand) or cand.startswith(wm):
        return "prefix"
    # Phonetic: first tokens sound alike but are spelled differently.
    # Identical first tokens are NOT phonetic (e.g. live "DESERT RLTY" vs
    # candidate "DESERT YARD" share the anchor word, not a sound-alike).
    wm_tok, cand_tok = wm.split()[0], cand.split()[0]
    if wm_tok != cand_tok and soundex(wm_tok) == soundex(cand_tok):
        return "phonetic"
    return None


def _parse_tsdr_body(body: bytes) -> dict:
    """Extract a live/dead signal from a TSDR case-status response.

    TSDR content-negotiates: JSON with ``Accept: application/json``,
    ST96 XML otherwise. Returns {"status_text": str|None,
    "dead": bool|None}. "dead" is True only on an explicit DEAD
    signal; anything unparseable leaves it None (unknown, not dead).
    """
    text = (body or b"").decode("utf-8", "replace").strip()
    if not text:
        return {"status_text": None, "dead": None}
    try:
        data = json.loads(text)
        return _tsdr_from_json(data)
    except Exception:
        pass
    try:
        root = _ET.fromstring(text)
    except Exception:
        return {"status_text": None, "dead": None}
    status_text: str | None = None
    dead: bool | None = None
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1].lower()
        val = (el.text or "").strip()
        if not val:
            continue
        if tag in ("livedeadindicator", "live-dead-indicator", "marklivedead"):
            dead = val.upper() == "DEAD"
            status_text = status_text or val
        elif tag in ("statuscode", "statusdescription", "markstatus"):
            status_text = status_text or val
    return {"status_text": status_text, "dead": dead}


def _tsdr_from_json(data, _depth: int = 0) -> dict:
    """Walk a TSDR JSON tree for a status / live-dead signal."""
    status_text: str | None = None
    dead: bool | None = None
    if isinstance(data, dict):
        for key, val in data.items():
            lk = str(key).lower()
            if isinstance(val, str) and val.strip():
                if "livedead" in lk or lk in ("live_dead", "marklivedead"):
                    dead = val.strip().upper() == "DEAD"
                    status_text = status_text or val.strip()
                elif lk in ("statuscode", "statusdescription", "status", "markstatus"):
                    status_text = status_text or val.strip()
            elif isinstance(val, (dict, list)) and _depth < 6:
                sub = _tsdr_from_json(val, _depth + 1)
                status_text = status_text or sub["status_text"]
                dead = sub["dead"] if dead is None else dead
    elif isinstance(data, list) and _depth < 6:
        for item in data:
            sub = _tsdr_from_json(item, _depth + 1)
            status_text = status_text or sub["status_text"]
            dead = sub["dead"] if dead is None else dead
    return {"status_text": status_text, "dead": dead}


def _tsdr_verify(serial: str, timeout: float = 10.0) -> tuple[dict | None, str | None]:
    """Verify one serial against the official TSDR API.

    Returns (parsed_status, error_reason). parsed_status is None on
    error. The key is read from the environment here, at call time,
    and is never logged or returned.
    """
    digits = re.sub(r"\D", "", serial or "")
    if not digits:
        return None, "TSDR verification needs a serial number"
    url = _TSDR_CASESTATUS.format(serial=digits)
    headers = {
        "Accept": "application/json",
        "USPTO-API-KEY": os.environ.get(USPTO_KEY_ENV, ""),
    }
    status, body, err = http_get(url, timeout=timeout, headers=headers)
    if status is None:
        return None, f"TSDR request failed: {err or 'transport error'}"
    if status in (401, 403):
        return None, f"TSDR auth failed (HTTP {status}) — check the USPTO key"
    if status == 404:
        # The gateway can return 404 for an invalid key; never read it
        # as "case not found".
        return None, "TSDR returned HTTP 404 — case not found or key rejected"
    if status == 429:
        return None, "TSDR rate-limited (HTTP 429)"
    if status != 200:
        return None, f"TSDR returned HTTP {status}"
    return _parse_tsdr_body(body), None


def _verify_matches_tsdr(matches: list[dict]) -> tuple[list[dict], str | None]:
    """Verify every companion match against TSDR. On ANY verification
    error returns ([], reason) — the tier must report unknown, never
    a companion-only result labelled "tsdr"."""
    verified: list[dict] = []
    for m in matches:
        parsed, err = _tsdr_verify(str(m.get("serial") or ""))
        if err is not None or parsed is None:
            return [], err or "TSDR verification failed"
        m = dict(m)
        m["tsdr_verified"] = True
        m["tsdr_status"] = parsed.get("status_text")
        if parsed.get("dead") is True:
            m["alive"] = False
        verified.append(m)
    return verified, None


def search_marks(wordmark: str, nice_class: str | None, size: int = 10,
                 alive_only: bool = True, all_words: bool = False) -> tuple[list[dict], str]:
    """Search live marks for a wordmark in a Nice class.

    ``nice_class=None`` searches live marks in EVERY class (v0.4 name
    check); each match still carries its own ``classes`` so callers can
    flag the ones in the classes the user cares about.

    Returns (matches, status) where status is 'ok' | 'unknown'.
    Each match: {wordmark, serial, status, alive, classes, kind}.
    Keyed matches also carry tsdr_verified=True and tsdr_status.
    """
    base = _discover_base()
    # all_words: every word must appear ("my ceo" won't pull in every
    # mark containing "my"). v0.3 storm runs keep the original match.
    match = ({"wordmark": {"query": wordmark, "operator": "and"}} if all_words
             else {"wordmark": wordmark})
    must: list[dict] = [{"match": match}]
    if nice_class:
        must.append({"term": {"internationalClass": nice_class}})
    if alive_only:
        must.append({"term": {"alive": True}})
    body = {
        "query": {"bool": {"must": must}},
        "size": size,
    }
    status, data, err = http_post_json(base + _SEARCH_PATH, body, timeout=20.0)
    if status is None or data is None:
        _set_last_error(f"companion API request failed: {err or 'transport error'}")
        return [], "unknown"
    if status in (403, 429):
        _set_last_error(f"companion API blocked/rate-limited (HTTP {status})")
        return [], "unknown"  # WAF / rate limit — never fake a clear
    if status != 200:
        _set_last_error(f"companion API returned HTTP {status}")
        return [], "unknown"
    matches: list[dict] = []
    for hit in (data.get("hits", {}) or {}).get("hits", []) or []:
        src = hit.get("source", {}) or {}
        kind = _classify_hit(src.get("wordmark") or "", wordmark)
        if kind is None:
            continue
        matches.append({
            "wordmark": src.get("wordmark"),
            "serial": src.get("serialNumber") or src.get("id"),
            "status": src.get("statusDescription"),
            "alive": bool(src.get("alive")),
            "classes": src.get("internationalClass"),
            "kind": kind,
        })
    if uspto_key_present():
        # Keyed path: TSDR verifies each match by serial number.
        # TSDR has no search endpoint, so discovery stays companion;
        # verification is what the key buys. Any verification error
        # makes the whole tier unknown — never companion-only results
        # labelled "tsdr".
        verified, tsdr_err = _verify_matches_tsdr(matches)
        if tsdr_err is not None:
            _set_last_error(tsdr_err)
            return [], "unknown"
        _set_last_error(None)
        return verified, "ok"
    _set_last_error(None)
    return matches, "ok"


_LAST_ERROR: str | None = None


def _set_last_error(err: str | None) -> None:
    global _LAST_ERROR
    _LAST_ERROR = err


def check_uspto(name: str, nice_class: str = "025") -> dict:
    """Check USPTO marks. "method" is the short code ("tsdr" | "companion");
    "method_detail" is the human-readable description."""
    matches, status = search_marks(name, nice_class)
    keyed = uspto_key_present()
    result = {
        "tier": 2,
        "name": "USPTO Trademark Search",
        "live": status == "ok",
        "method": "tsdr" if keyed else "companion",
        "method_detail": (
            "Companion API finds candidates; each match verified against the official "
            "TSDR API (tsdrapi.uspto.gov, USPTO-API-KEY header). TSDR has no wordmark-"
            "search endpoint — verification is by serial number. Implemented, needs a "
            "live key to verify."
            if keyed else
            "POST tmsearch.uspto.gov companion API (undocumented, no key); live marks "
            "only, Nice Class " + nice_class
        ),
        "nice_class": nice_class,
        "status": status,
        "matches": matches,
        "exact_live": any(m["kind"] == "exact" and m["alive"] for m in matches),
    }
    if _LAST_ERROR is not None:
        result["error"] = _LAST_ERROR
    return result


def _class_codes(classes) -> list[str]:
    """Normalize a hit's class field ("041", "IC 041", 41, [..]) to 3-digit codes."""
    if classes is None:
        return []
    items = classes if isinstance(classes, (list, tuple)) else [classes]
    out: list[str] = []
    for item in items:
        for digits in re.findall(r"\d{1,3}", str(item)):
            code = digits.zfill(3)
            if code not in out:
                out.append(code)
    return out


def query_variants(name: str) -> list[str]:
    """Spellings to search for one name: as typed, camelCase split, and
    squashed. 'myCEO' -> ['myCEO', 'my CEO']; 'My CEO' -> ['My CEO', 'MyCEO']."""
    raw = (name or "").strip()
    out = [raw]
    split = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", raw)
    if split != raw:
        out.append(split)
    squashed = re.sub(r"\s+", "", raw)
    if squashed != raw and squashed not in out:
        out.append(squashed)
    return [v for v in out if v]


# Descriptive or filler words that don't carry a name on their own. A
# compound like "Hermes Organizer" lives or dies on "Hermes", not on
# "Organizer", so main-word searches skip these.
GENERIC_WORDS = {
    "the", "and", "for", "with", "my", "our", "your", "get", "go", "try", "use",
    "co", "inc", "llc", "ltd", "corp", "company", "group", "hq", "global", "usa",
    "app", "apps", "ai", "pro", "plus", "max", "hub", "lab", "labs", "studio",
    "studios", "works", "tools", "tool", "kit", "box", "cloud", "online", "digital",
    "media", "agency", "systems", "system", "tech", "software", "solutions",
    "services", "service", "consulting", "partners", "network", "plugin", "plugins",
    "organizer", "manager", "pack", "kit", "assistant", "agent", "agents", "bot", "shop", "store",
    "supply", "goods", "club", "collective", "society", "brand", "brands", "design",
    "creative", "marketing", "management", "holdings", "ventures", "capital",
    "enterprises", "international", "national", "official", "best", "new", "first",
}


def key_words(name: str, limit: int = 2) -> list[str]:
    """The words a multi-word name leans on: 'Hermes Organizer' -> ['hermes'].
    Single-word names return [] (the whole-name search already covers them)."""
    # Split on spaces and punctuation only: "BrandStorm AI" -> brandstorm, ai.
    # A single token (myCEO, TaskTidy) is left to the whole-name search.
    words = [w for w in _norm(name).split() if w]
    if len(words) < 2:
        return []
    out: list[str] = []
    for w in words:
        if len(w) >= 3 and w not in GENERIC_WORDS and not w.isdigit() and w not in out:
            out.append(w)
    return out[:limit]


def check_key_words(name: str, target_classes: list[str] | None = None, size: int = 50) -> list[dict]:
    """Live marks that are exactly one main word of a multi-word name.

    Each entry: {word, status, marks:[{wordmark, serial, class_codes, in_target}],
    count, capped}. A failed search is status 'unknown', never 'clear'."""
    targets = [c.zfill(3) for c in (target_classes or []) if str(c).strip()]
    out = []
    for word in key_words(name):
        hits, st = search_marks(word, None, size=size, all_words=True)
        if st != "ok":
            out.append({"word": word, "status": "unknown", "marks": [], "count": 0,
                        "error": _LAST_ERROR})
            continue
        marks = []
        for m in hits:
            if _norm(m.get("wordmark") or "") != word:
                continue
            codes = _class_codes(m.get("classes"))
            marks.append(dict(m, class_codes=codes,
                              in_target=bool(targets) and any(c in targets for c in codes)))
        marks.sort(key=lambda m: (not m["in_target"], str(m.get("serial"))))
        out.append({"word": word, "status": "ok", "marks": marks, "count": len(marks),
                    "capped": len(hits) >= size})
    return out


# ---------- v0.6 all-class sweep ----------
# The companion API returns at most `size` hits per request, ranked by
# relevance. A popular word can have hundreds of live marks, so reading
# only the first 25 can hide classes. The sweep pages through the results
# (SWEEP_PAGE per request, up to SWEEP_PAGES requests per spelling, so up to 1,000 marks) and
# says how many of the live marks it actually read. A class with no match
# is reported as "no match" only when every live mark containing the name
# was read; otherwise it is "not fully checked". Never a fake clear.
SWEEP_PAGE = 100
SWEEP_PAGES = 10
ALL_CLASSES = ["%03d" % n for n in range(1, 46)]


def _total_of(data: dict) -> int | None:
    hits = (data or {}).get("hits") or {}
    for key in ("totalValue", "total"):
        val = hits.get(key)
        if isinstance(val, dict):
            val = val.get("value")
        if isinstance(val, (int, float)):
            return int(val)
        if isinstance(val, str) and val.isdigit():
            return int(val)
    return None


def _search_page(wordmark: str, offset: int, size: int, alive_only: bool = True):
    """One companion-API page. Returns (raw_sources, total, error)."""
    base = _discover_base()
    must: list[dict] = [{"match": {"wordmark": {"query": wordmark, "operator": "and"}}}]
    if alive_only:
        must.append({"term": {"alive": True}})
    body = {"query": {"bool": {"must": must}}, "size": size}
    if offset:
        body["from"] = offset
    status, data, err = http_post_json(base + _SEARCH_PATH, body, timeout=20.0)
    if status is None or data is None:
        return None, None, f"companion API request failed: {err or 'transport error'}"
    if status in (403, 429):
        return None, None, f"companion API blocked/rate-limited (HTTP {status})"
    if status != 200:
        return None, None, f"companion API returned HTTP {status}"
    srcs = [h.get("source", {}) or {} for h in ((data.get("hits") or {}).get("hits") or [])]
    return srcs, _total_of(data), None


def sweep_marks(wordmark: str, page_size: int = SWEEP_PAGE, max_pages: int = SWEEP_PAGES) -> dict:
    """Read live marks containing every word of ``wordmark``, in every class.

    Returns {status, error, read, total, complete, sources}. ``complete``
    is True only when the number of distinct marks read reaches the total
    the API reported. If the API ignores paging (a page brings nothing
    new), the sweep stops and ``complete`` stays False unless all were read.
    """
    seen: dict[str, dict] = {}
    total: int | None = None
    ran_out = False  # the API returned a short page: nothing more to read
    for page in range(max_pages):
        srcs, tot, err = _search_page(wordmark, page * page_size, page_size)
        if err is not None:
            if page == 0:
                return {"status": "unknown", "error": err, "read": 0, "total": None,
                        "complete": False, "sources": []}
            break  # keep what we read; coverage says it's partial
        if tot is not None:
            total = tot
        new = 0
        for src in srcs:
            key = str(src.get("serialNumber") or src.get("id") or src.get("wordmark"))
            if key not in seen:
                seen[key] = src
                new += 1
        if len(srcs) < page_size:
            ran_out = True
            break
        if not new:
            break  # paging ignored: this page repeated the last one
        if total is not None and len(seen) >= total:
            break
    read = len(seen)
    if total is None:
        complete = ran_out  # no total reported: only a short last page proves the end
    else:
        complete = read >= total
    return {"status": "ok", "error": None, "read": read, "total": total if total is not None else read,
            "complete": bool(complete), "sources": list(seen.values())}


def class_report(matches: list[dict], complete: bool) -> list[dict]:
    """One row per Nice class 001-045: what the sweep found there.

    state: 'exact' (a live mark with this exact name), 'similar' (live
    marks close in spelling or sound), 'none' (every live mark was read
    and nothing here) or 'unchecked' (the read was partial, so an empty
    class can't be called clear)."""
    rows = []
    for code in ALL_CLASSES:
        here = [m for m in matches if code in (m.get("class_codes") or [])]
        exact = [m for m in here if m.get("kind") == "exact"]
        similar = [m for m in here if m.get("kind") != "exact"]
        state = "exact" if exact else ("similar" if similar else ("none" if complete else "unchecked"))
        rows.append({
            "code": code, "state": state, "exact": len(exact), "similar": len(similar),
            "marks": [m.get("wordmark") for m in (exact + similar)[:3]],
        })
    return rows


def _local_match(src: dict, variants: list[str]) -> dict | None:
    rank = {"exact": 0, "prefix": 1, "phonetic": 2}
    best = None
    for v in variants:
        k = _classify_hit(src.get("wordmark") or "", v)
        if k and (best is None or rank[k] < rank[best]):
            best = k
    if best is None:
        return None
    return {
        "wordmark": src.get("wordmark"),
        "serial": src.get("serialNumber") or src.get("id"),
        "status": src.get("statusDescription"),
        "alive": bool(src.get("alive")),
        "classes": src.get("internationalClass"),
        "kind": best,
    }


MATCHES_KEPT = 60  # matches returned to the page (the class table counts them all)


def check_uspto_all(name: str, target_classes: list[str] | None = None, size: int = 25) -> dict:
    """Single-name check: live marks in ALL 45 classes, with the user's
    target classes flagged. Sweeps every spelling from query_variants
    (paging past the first results), merges hits by serial and matches
    locally (exact/prefix/phonetic) against every variant, so 'MYCEO' is
    exact for 'myCEO' and 'My CEO'. Adds a per-class table and says how
    many live marks were read out of how many exist.

    A blocked or failed first search makes the tier "unknown", never a clear.
    """
    from concurrent.futures import ThreadPoolExecutor

    targets = [c.zfill(3) for c in (target_classes or []) if str(c).strip()]
    variants = query_variants(name)
    with ThreadPoolExecutor(max_workers=max(1, len(variants))) as pool:
        sweeps = list(pool.map(sweep_marks, variants))
    status, error = "ok", None
    for sw in sweeps:
        if sw["status"] != "ok":
            status, error = "unknown", sw["error"]
            break
    merged: dict[str, dict] = {}
    rank = {"exact": 0, "prefix": 1, "phonetic": 2}
    if status == "ok":
        for sw in sweeps:
            for src in sw["sources"]:
                m = _local_match(src, variants)
                if m is None:
                    continue
                key = str(m.get("serial") or m.get("wordmark"))
                prev = merged.get(key)
                if prev is None or rank[m["kind"]] < rank[prev["kind"]]:
                    merged[key] = m
    matches = []
    for m in merged.values():
        codes = _class_codes(m.get("classes"))
        matches.append(dict(m, class_codes=codes,
                            in_target=bool(targets) and any(c in targets for c in codes)))
    matches.sort(key=lambda m: (not m["in_target"], rank.get(m["kind"], 9), str(m.get("wordmark"))))
    keyed = uspto_key_present()
    if keyed and status == "ok":
        # Keyed: TSDR confirms each kept match by serial. Any error makes
        # the tier unknown, never companion-only results labelled "tsdr".
        verified, tsdr_err = _verify_matches_tsdr(matches[:MATCHES_KEPT])
        if tsdr_err is not None:
            status, error, matches = "unknown", tsdr_err, []
        else:
            matches = verified + matches[MATCHES_KEPT:]
    complete = status == "ok" and all(sw["complete"] for sw in sweeps)
    # Spellings overlap ("myCEO" / "my CEO"), so count distinct marks read and
    # report the largest total any one spelling has.
    read = len({str(src.get("serialNumber") or src.get("id") or src.get("wordmark"))
                for sw in sweeps for src in sw["sources"]})
    total = max([sw["total"] or 0 for sw in sweeps] + [read])
    coverage = {
        "complete": complete,
        "read": read,
        "total": total,
        "spellings": [{"query": v, "read": sw["read"], "total": sw["total"], "complete": sw["complete"]}
                      for v, sw in zip(variants, sweeps)],
    }
    rows = class_report(matches, complete) if status == "ok" else []

    # History: dead marks with this exact name (cancelled, abandoned,
    # expired). They don't block a name, but they tell the story.
    history: dict[str, dict] = {}
    if status == "ok":
        for variant in variants:
            dead, dst = search_marks(variant, None, size=10, alive_only=False, all_words=True)
            if dst != "ok":
                continue
            for m in dead:
                if m.get("alive"):
                    continue
                if any(_classify_hit(m.get("wordmark") or "", v) == "exact" for v in variants):
                    history[str(m.get("serial") or m.get("wordmark"))] = dict(
                        m, kind="exact", class_codes=_class_codes(m.get("classes")))
    words = check_key_words(name, targets) if status == "ok" else []
    exact_all = [m for m in matches if m["kind"] == "exact" and m["alive"]]
    result = {
        "tier": 2,
        "name": "USPTO Trademark Search",
        "live": status == "ok",
        "method": "tsdr" if uspto_key_present() else "companion",
        "method_detail": (
            "tmsearch.uspto.gov companion API (undocumented, no key); live marks in "
            "every class, spellings searched: " + ", ".join(variants)
        ),
        "nice_class": ",".join(targets) if targets else "all",
        "target_classes": targets,
        "status": status,
        "matches": matches[:MATCHES_KEPT] if status == "ok" else [],
        "match_counts": {
            "exact": len(exact_all),
            "similar": len([m for m in matches if m["kind"] != "exact"]),
            "kept": min(len(matches), MATCHES_KEPT),
        },
        "coverage": coverage if status == "ok" else {"complete": False, "read": 0, "total": 0, "spellings": []},
        "classes": rows,
        "exact_live": bool(exact_all),
        "exact_live_in_target": any(m["in_target"] for m in exact_all),
        "history": list(history.values()) if status == "ok" else [],
        "key_words": words,
        "keyed_verification": keyed and status == "ok",
        "key_note": ("Live marks come from USPTO's public search without a key. The official "
                     "USPTO API key would let each match be confirmed against its official "
                     "status record (TSDR). Not set up, so matches are as the public search shows them."),
    }
    if error:
        result["error"] = error
    return result
