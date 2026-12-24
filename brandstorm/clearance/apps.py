"""App store check: Apple's App Store by its public, keyless iTunes Search API.

GET https://itunes.apple.com/search?term=<name>&entity=software&country=us
answers JSON with each app's trackName, sellerName and trackViewUrl. No key,
no sign-in, no scraping. An app named exactly like the candidate (ignoring a
": tagline" or " - tagline" after the name, case and spacing) is "taken";
a clean answer with no such app is "open" for Apple only. Google Play has
no official search API, so it stays unknown with a manual link, never guessed.
"""

from __future__ import annotations

import json
import re
import urllib.parse

from . import http_get

SEARCH = "https://itunes.apple.com/search"
_SPLIT = re.compile(r"\s*(?::|\s[-–—|]\s)\s*")


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())


def app_base_name(track_name: str) -> str:
    """'Calm: Sleep & Meditation' -> 'Calm'; 'Notion - notes, docs' -> 'Notion'."""
    return _SPLIT.split(track_name or "", maxsplit=1)[0].strip()


def build_url(name: str, limit: int = 25) -> str:
    return SEARCH + "?" + urllib.parse.urlencode(
        {"term": name, "entity": "software", "country": "us", "limit": str(limit)})


def classify(name: str, results: list[dict]) -> dict:
    target = _norm(name)
    exact = []
    for r in results:
        if not isinstance(r, dict):
            continue
        track = str(r.get("trackName") or "")
        if target and (_norm(app_base_name(track)) == target or _norm(track) == target):
            url = str(r.get("trackViewUrl") or "")
            exact.append({"name": track[:120], "seller": str(r.get("sellerName") or "")[:120],
                          "url": url if url.startswith("https://apps.apple.com/") else None})
    return {"status": "taken" if exact else "open", "matches": exact[:5]}


def check_apps(name: str, timeout: float = 10.0) -> dict:
    url = build_url(name)
    status, body, err = http_get(url, timeout=timeout, headers={"Accept": "application/json"})
    apple: dict
    if status != 200:
        apple = {"status": "unknown", "matches": [],
                 "reason": f"App Store search didn't answer ({err or 'HTTP ' + str(status)})."}
    else:
        try:
            data = json.loads(body or b"{}")
            results = data.get("results")
            if not isinstance(results, list):
                raise ValueError("no results list")
            apple = classify(name, results)
        except Exception:
            apple = {"status": "unknown", "matches": [], "reason": "App Store search sent an unreadable answer."}
    return {
        "tier": 5,
        "name": "App stores",
        "apple": apple,
        "google_play": {"status": "unknown",
                        "reason": "Google Play has no official search API, so it isn't checked automatically."},
        "method": "Apple: iTunes Search API (keyless, official). Google Play: manual link only.",
    }
