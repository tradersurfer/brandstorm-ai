"""Deeper checks for paid plans, built on the Full Report engine.

Each plan is a step up (Adrian's Dec 23 spec, Pro cap lifted Dec 30):
- Starter: registered companies (GLEIF, SEC) plus up to 2 web searches a check.
- Pro: Starter, plus spelling variants through USPTO (up to 5), code and
  plugin registries and Wikipedia on every check. Paid web searches (up to 5
  a check) stay on the first PRO_WEB_MONTHLY checks a month, then drop to
  Starter's 2, so a heavy month stays predictable.
Web searches run only with a search key. Repeat names reuse a cached answer
for CACHE_DAYS on the same server instance, so they cost nothing.
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor

from ..generator import compact as _compact
from . import analysis, sources, variants

PRO_WEB_MONTHLY = 200
CACHE_DAYS = 7
PLANS = {
    "starter": {"web": 2, "variants": 0,
                "sources": [sources.gleif, sources.sec]},
    "pro": {"web": 5, "variants": 5,
            "sources": [sources.gleif, sources.sec, sources.wikipedia, sources.github_repos,
                        sources.github_account, sources.npm, sources.pypi, sources.wordpress, sources.vscode]},
}

_cache: dict[tuple, tuple[float, dict]] = {}
_lock = threading.Lock()


def _cached(key: tuple):
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_DAYS * 86400:
            return hit[1]
    return None


def _store(key: tuple, value: dict) -> None:
    with _lock:
        if len(_cache) > 500:
            _cache.clear()
        _cache[key] = (time.time(), value)


def layer_for(plan: str) -> str | None:
    """Which deep layer a check gets: 'pro', 'starter' or None (free)."""
    return plan if plan in PLANS else None


def web_limit(layer: str, used_this_month: int) -> int:
    """Paid web searches this check may use."""
    if layer == "pro" and used_this_month >= PRO_WEB_MONTHLY:
        return PLANS["starter"]["web"]
    return PLANS[layer]["web"]


def run_layer(name: str, layer: str, base: dict, targets: list[str] | None = None, web: int | None = None) -> dict:
    """The deep layer for one checked name. base is the standard check result."""
    from .report import Budget, _variant_marks
    cfg = PLANS[layer]
    web = cfg["web"] if web is None else web
    key = (layer, web, sources.norm(name), tuple(sorted(targets or [])))
    hit = _cached(key)
    if hit is not None:
        return dict(hit, cached=True)
    budget = Budget(web=web, ai_usd=0, variants=cfg["variants"])
    c = _compact(name)
    checklist = variants.checklist(name, limit=cfg["variants"]) if cfg["variants"] else []
    with ThreadPoolExecutor(max_workers=10) as pool:
        f_src = [pool.submit(fn, name, c) for fn in cfg["sources"]]
        f_web = pool.submit(sources.web_search, name, c, budget)
        f_var = [pool.submit(_variant_marks, v, targets or []) for v in checklist]
        found = [f.result() for f in f_src] + [f_web.result()]
        vars_ = [f.result() for f in f_var]
    rs = analysis.risks({"base": {"name": name, "compact": c}, "variants": vars_, "sources": found})
    out = {"layer": layer, "sources": found, "variants": vars_, "risks": rs[:5],
           "budget": budget.info(), "cached": False}
    _store(key, out)
    return out
