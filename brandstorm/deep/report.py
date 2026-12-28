"""Full Report: the deep screen for one name ($29, one-time).

Runs on top of the standard name check:
1. Standard check, with more domain endings (domains, USPTO all classes,
   states, handles, Apple App Store).
2. Variant checklist through USPTO (spacing, plural, sound-alike, main word).
3. Common-law sweep: code registries, plugin stores, registered companies,
   Wikipedia, and the open web when a search key is set.
4. Strength, confusion risk, a green/yellow/red verdict and the riskiest
   conflicts, each pointing at its source.
5. A methods log with every search, including zero results, blocked ones
   and places that couldn't be searched.

Cost is capped per run by a Budget (web searches and AI spend). Everything
here is keyless except the optional web search. Screening, not legal advice.
"""

from __future__ import annotations

import datetime as _dt
import threading
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from ..check import DISCLAIMER, check_name, tsdr_link
from ..clearance import apps as _apps
from ..clearance import uspto as _uspto
from ..generator import compact as _compact
from ..keys import llm_key_present, search_key_present
from . import analysis, sources, variants

VERSION = "full-report-1"
REPORT_TLDS = ["com", "co", "ai", "app", "io", "net", "org", "dev", "xyz", "us"]

ATTORNEY_NOTE = (
    "This is a screening report, not a legal clearance opinion. Before you file a trademark, "
    "rename a company or launch, have a trademark attorney run a full clearance search and "
    "advise on the classes and goods that matter to you."
)


class Budget:
    """Per-run caps so cost stays predictable. Thread-safe counters.

    web: paid web searches allowed this run. ai_usd: AI spend allowed."""

    def __init__(self, web: int = 25, ai_usd: float = 0.25, variants: int = 10):
        self.web_cap, self.ai_cap, self.variant_cap = web, ai_usd, variants
        self.web_used, self.ai_used = 0, 0.0
        self._lock = threading.Lock()

    def take_web(self, n: int = 1) -> bool:
        with self._lock:
            if self.web_used + n > self.web_cap:
                return False
            self.web_used += n
            return True

    def take_ai(self, usd: float) -> bool:
        with self._lock:
            if self.ai_used + usd > self.ai_cap:
                return False
            self.ai_used += usd
            return True

    def info(self) -> dict:
        return {"web_searches": {"used": self.web_used, "cap": self.web_cap},
                "ai_usd": {"used": round(self.ai_used, 4), "cap": self.ai_cap},
                "variants_cap": self.variant_cap,
                "estimated_cost_usd": round(self.web_used * WEB_SEARCH_USD + self.ai_used, 4)}


# Brave Search API list price, Dec 2026: $5 per 1,000 requests.
WEB_SEARCH_USD = 0.005

# Plan presets (approved by Adrian Dec 28, 2026).
FULL_REPORT_BUDGET = {"web": 25, "ai_usd": 0.25, "variants": 10}


def _variant_marks(v: dict, targets: list[str]) -> dict:
    """One USPTO search for one variant spelling: live marks in every class
    whose wordmark is exactly that variant."""
    hits, st = _uspto.search_marks(v["variant"], None, size=50, all_words=True)
    out = dict(v, status=st, exact_marks=[], query=v["variant"],
               search_url="https://tmsearch.uspto.gov/search/search-results?query="
                          + urllib.parse.quote(v["variant"]))
    if st != "ok":
        out["error"] = _uspto._LAST_ERROR
        return out
    want = sources.norm(v["variant"])
    for m in hits:
        if not m.get("alive", True) or sources.norm(m.get("wordmark") or "") != want:
            continue
        codes = _uspto._class_codes(m.get("classes"))
        out["exact_marks"].append(dict(m, class_codes=codes, tsdr_url=tsdr_link(m.get("serial")),
                                       in_target=bool(targets) and any(c in targets for c in codes)))
    out["exact_marks"].sort(key=lambda m: not m["in_target"])
    out["exact_marks"] = out["exact_marks"][:10]
    out["count"] = len(hits)
    return out


def _methods(report: dict) -> list[dict]:
    """Every search the report ran, in the order a reader checks them."""
    base = report["base"]
    log: list[dict] = []

    def add(tier, what, query, status, count=None, url=None, note=None):
        log.append({"tier": tier, "what": what, "query": query, "status": status,
                    "count": count, "url": url, "note": note})

    dom = base.get("domain") or {}
    for tld, st in (dom.get("tlds") or {}).items():
        add("Domains", f".{tld}", f"{base['compact']}.{tld}", st,
            note=dom.get("method_detail") if tld == "com" else None)
    us = base.get("uspto") or {}
    cov = us.get("coverage") or {}
    for sp in cov.get("spellings") or []:
        add("USPTO", "Live marks, every class", sp["query"], us.get("status"),
            count=sp.get("total"), url="https://tmsearch.uspto.gov/search/search-results?query="
                                        + urllib.parse.quote(sp["query"]),
            note=f"Read {sp.get('read')} of {sp.get('total')}" + ("" if sp.get("complete") else ", not all read"))
    if us.get("status") != "ok":
        add("USPTO", "Live marks, every class", base["name"], "unknown", note=us.get("error"))
    for kw in us.get("key_words") or []:
        add("USPTO", "Main word on its own", kw["word"], kw.get("status"), count=kw.get("count"))
    for v in report.get("variants") or []:
        add("USPTO variants", v["why"], v["variant"], v["status"], count=len(v.get("exact_marks") or []),
            url=v.get("search_url"), note=v.get("error"))
    for code, entry in ((base.get("state") or {}).get("states") or {}).items():
        st = "ok" if entry.get("check") == "live" else ("manual" if entry.get("check") == "manual" else "unknown")
        add("States", f"{code} business registry", base["name"], st,
            url=entry.get("query_url") or entry.get("manual_url") or entry.get("url"), note=entry.get("reason") or None)
    soc = base.get("social") or {}
    for platform, handles in (soc.get("platforms") or {}).items():
        if not isinstance(handles, dict) or not handles:
            continue
        answered = [st for st in handles.values() if st != "unknown"]
        add("Social handles", platform, ", ".join(f"@{h}" for h in handles),
            "ok" if answered else "manual",
            note="; ".join(f"@{h} {st}" for h, st in handles.items()) if answered
            else "This site gives no public signal without a sign-in.")
    apps = base.get("apps") or {}
    apple = apps.get("apple") or {}
    add("App stores", "Apple App Store", base["name"], {"taken": "ok", "open": "ok"}.get(apple.get("status"), "unknown"),
        count=len(apple.get("matches") or []), note=apple.get("reason"))
    add("App stores", "Google Play", base["name"], "manual",
        url="https://play.google.com/store/search?c=apps&q=" + urllib.parse.quote(base["name"]),
        note="No public search API. Not checked: open the link.")
    for s in report.get("sources") or []:
        add(s["group"].capitalize() if s["group"] != "web" else "Web", s["label"], s["query"], s["status"],
            count=s.get("count") if s["status"] == "ok" else None, url=s.get("search_url"),
            note=s.get("error") or s.get("note"))
    return log


def run_full_report(name: str, classes: list[str] | None = None, states: list[str] | None = None,
                    region: str | None = None, budget: Budget | None = None) -> dict:
    """The Full Report for one name. Never raises for a source failure:
    a failed source is logged as unknown and keeps the verdict off green."""
    name = (name or "").strip()
    if not name:
        raise ValueError("name is required")
    budget = budget or Budget(**FULL_REPORT_BUDGET)
    started = _dt.datetime.now(_dt.timezone.utc)
    c = _compact(name)
    targets = [x.zfill(3) for x in (classes or []) if str(x).strip()]
    checklist = variants.checklist(name, limit=budget.variant_cap)
    with ThreadPoolExecutor(max_workers=12) as pool:
        f_base = pool.submit(check_name, name, targets, states, region, REPORT_TLDS, True)
        f_vars = [pool.submit(_variant_marks, v, targets) for v in checklist]
        f_src = [pool.submit(fn, name, c) for fn in sources.KEYLESS]
        f_web = pool.submit(sources.web_search, name, c, budget)
        base = f_base.result()
        found_variants = [f.result() for f in f_vars]
        found_sources = [f.result() for f in f_src] + [f_web.result()]
    if ((base.get("apps") or {}).get("apple") or {}).get("status") == "unknown":
        # Apple's search sometimes refuses one request in a burst; one retry is cheap.
        retry = _apps.check_apps(name)
        if (retry.get("apple") or {}).get("status") != "unknown":
            base["apps"] = retry
    found_sources += sources.manual_sources(name)
    report = {"name": name, "compact": c, "version": VERSION, "base": base,
              "variants": found_variants, "sources": found_sources}
    report["strength"] = analysis.strength(name, base.get("uspto"))
    report["verdict"] = analysis.verdict(report)
    report["methods"] = _methods(report)
    ended = _dt.datetime.now(_dt.timezone.utc)
    report.update({
        "keys": {"web_search": search_key_present(), "ai": llm_key_present()},
        "budget": budget.info(),
        "disclaimer": DISCLAIMER,
        "attorney_note": ATTORNEY_NOTE,
        "checked_at": started.isoformat(),
        "duration_seconds": round((ended - started).total_seconds(), 1),
        "counts": {
            "searches": len(report["methods"]),
            "answered": sum(1 for m in report["methods"] if m["status"] in ("ok", "taken", "open", "available")),
            "not_checked": sum(1 for m in report["methods"] if m["status"] in ("manual", "skipped")),
            "unknown": sum(1 for m in report["methods"] if m["status"] == "unknown"),
        },
    })
    return report
