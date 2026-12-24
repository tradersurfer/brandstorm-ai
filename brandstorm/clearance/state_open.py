"""Tier 3 — keyless state open-data lookups (v0.4, web-safe).

Some states publish their business-entity registry as an open Socrata
dataset. Those answer a plain HTTPS GET with no key, no browser and no
CAPTCHA, so they work from a serverless web app where the Playwright
adapters (state_live.py) cannot run.

Each lookup uses SoQL full-text search (``$q``) and then matches entity
names LOCALLY, so it does not depend on each dataset's column names:
every string value in a returned row is compared to the candidate.

Outcomes follow the tier rules: a failed or blocked request is
"unknown" with the reason — never a guessed clear. A dataset that holds
only ACTIVE entities (NY) can say "no active entity with this name";
it says nothing about inactive or dissolved ones, and the note says so.

Dataset IDs (verified against public listings 2026-12-18; re-check
with scripts/verify_registries.py if a state moves its portal):
- NY  data.ny.gov        n9v6-gdp6  Active Corporations: Beginning 1800
- CO  data.colorado.gov  4ykn-tg5h  Business Entities in Colorado
- OR  data.oregon.gov    tckn-sxa6  Active Businesses - ALL
- CT  data.ct.gov        n7gp-d28j  Business Registry (master)
- PA  data.pa.gov        xvd7-5r2c  Business entity filings
- TX  data.texas.gov     9cir-efmm  Active Franchise Tax Permit Holders
      (corporations, LLCs, partnerships and other franchise-tax filers;
      sole proprietors and assumed names (DBAs) are not in it. Checked
      live 2026-12-24: $q search returns taxpayer_name rows.)
"""

from __future__ import annotations

import json
import re
import urllib.parse

from . import http_get

DATASETS: dict[str, dict] = {
    "NY": {"host": "data.ny.gov", "id": "n9v6-gdp6",
           "label": "NY Active Corporations (open data)", "active_only": True},
    "CO": {"host": "data.colorado.gov", "id": "4ykn-tg5h",
           "label": "Colorado Business Entities (open data)", "active_only": False},
    "OR": {"host": "data.oregon.gov", "id": "tckn-sxa6",
           "label": "Oregon Active Businesses (open data)", "active_only": True},
    "CT": {"host": "data.ct.gov", "id": "n7gp-d28j",
           "label": "Connecticut Business Registry (open data)", "active_only": False},
    "PA": {"host": "data.pa.gov", "id": "xvd7-5r2c",
           "label": "Pennsylvania business entities (open data)", "active_only": False},
    "TX": {"host": "data.texas.gov", "id": "9cir-efmm",
           "label": "Texas franchise tax permit holders (open data)", "active_only": False,
           "note": ("Texas Comptroller list of franchise-tax filers (corporations, LLCs, partnerships). "
                    "Sole proprietors and assumed names (DBAs) are not in it, so check the SOSDirect "
                    "search too before you rely on it.")},
}

# Entity-type words dropped before comparing names ("MyCEO LLC" == "MyCEO").
_SUFFIXES = {
    "llc", "l l c", "inc", "incorporated", "corp", "corporation", "co", "company",
    "ltd", "limited", "lp", "llp", "pllc", "pc", "pa", "the",
}


def has_open_data(code: str) -> bool:
    return (code or "").upper() in DATASETS


def norm_entity(text: str) -> str:
    words = re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split()
    while words and words[-1] in _SUFFIXES:
        words.pop()
    while words and words[0] == "the":
        words.pop(0)
    return " ".join(words)


def _squash(text: str) -> str:
    return norm_entity(text).replace(" ", "")


def _row_names(row: dict) -> list[str]:
    """String values in a row that look like names (skip ids, dates, numbers)."""
    out = []
    for key, val in row.items():
        if not isinstance(val, str) or not val.strip():
            continue
        k = key.lower()
        if "name" in k or k in ("entity", "business"):
            out.append(val.strip())
    return out


def _status_of(row: dict) -> str | None:
    for key, val in row.items():
        if "status" in key.lower() and isinstance(val, str):
            return val
    return None


def build_url(code: str, name: str, limit: int = 25) -> str:
    ds = DATASETS[code.upper()]
    query = urllib.parse.urlencode({"$q": name, "$limit": str(limit)})
    return f"https://{ds['host']}/resource/{ds['id']}.json?{query}"


def classify_rows(name: str, rows: list[dict]) -> dict:
    """Local matching: exact (same name after dropping LLC/Inc) or similar
    (one contains the other). Returns found/exact/evidence/similar."""
    target, target_sq = norm_entity(name), _squash(name)
    exact: list[dict] = []
    similar: list[dict] = []
    for row in rows:
        for value in _row_names(row):
            n, sq = norm_entity(value), _squash(value)
            if not n:
                continue
            hit = {"entity": value, "status": _status_of(row)}
            if n == target or sq == target_sq:
                exact.append(hit)
                break
            if target_sq and (target_sq in sq or sq in target_sq):
                similar.append(hit)
                break
    return {
        "found": bool(exact),
        "exact": bool(exact),
        "evidence": (exact or similar)[:5] or None,
        "similar_count": len(similar),
    }


def check_open_data(name: str, code: str, timeout: float = 20.0) -> dict:
    """One state, one name. Shape matches state_live outcomes."""
    code = code.upper()
    ds = DATASETS[code]
    url = build_url(code, name)
    status, body, err = http_get(url, timeout=timeout, headers={"Accept": "application/json"})
    base = {"method": "open-data", "source": ds["label"], "query_url": url}
    if status is None:
        return dict(base, status="unknown", found=None, exact=False, evidence=None,
                    reason=f"open-data request failed: {err or 'transport error'}")
    if status != 200:
        return dict(base, status="unknown", found=None, exact=False, evidence=None,
                    reason=f"open-data portal returned HTTP {status}")
    try:
        rows = json.loads(body or b"[]")
        if not isinstance(rows, list):
            raise ValueError("not a list")
    except Exception:
        return dict(base, status="unknown", found=None, exact=False, evidence=None,
                    reason="open-data portal returned an unreadable body")
    outcome = classify_rows(name, rows)
    note = ds.get("note") or ("Dataset lists ACTIVE entities only; inactive or dissolved names are not covered."
                              if ds["active_only"] else "Dataset includes active and inactive entities.")
    return dict(base, status="live", reason=note, **outcome)
