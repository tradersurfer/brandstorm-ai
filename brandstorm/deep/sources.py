"""Full Report common-law sources: who already uses the name outside USPTO.

Every source returns the same shape, so the report, the methods log and
the tests treat them alike:

    {"key": "npm", "label": "npm packages", "group": "code",
     "status": "ok" | "unknown" | "manual" | "skipped",
     "query": "what was searched", "search_url": "page a person can open",
     "hits": [{"title", "url", "detail", "exact"}], "exact": bool,
     "count": int, "error"?: str, "note"?: str}

Rules (same as the rest of NameSift):
- A source that errors, blocks or answers in a shape we don't know is
  "unknown", never "ok with no hits". Unknown is never a clear.
- "manual" means there is no keyless way to search it: the report gives
  the link and says it wasn't checked.
- A hit's link is kept only when it points at that source's own site.
- No key is needed for any source except the web search, which runs only
  when BRANDSTORM_SEARCH_KEY is set and the caller's budget allows it.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from ..clearance import USER_AGENT, http_get
from ..keys import SEARCH_KEY_ENV, search_key_present

TIMEOUT = 8.0
MAX_HITS = 8

# Words a company adds to its legal name; ignored when comparing names.
ENTITY_SUFFIXES = {
    "inc", "incorporated", "llc", "l", "c", "ltd", "limited", "corp", "corporation", "co",
    "company", "plc", "gmbh", "ag", "sa", "sas", "srl", "bv", "nv", "pty", "pllc", "lp",
    "llp", "holdings", "group", "the",
}


def norm(text: str) -> str:
    """Lower case, letters and digits only: 'Name-Sift, Inc.' -> 'namesiftinc'."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def norm_entity(text: str) -> str:
    """Company name without legal suffixes: 'NameSift Holdings, LLC' -> 'namesift'."""
    words = [w for w in re.split(r"[^a-z0-9]+", (text or "").lower()) if w]
    while words and words[-1] in ENTITY_SUFFIXES:
        words.pop()
    while words and words[0] == "the":
        words.pop(0)
    return "".join(words)


def safe_url(url: str | None, *hosts: str) -> str | None:
    """Keep a link only when it is https on one of the source's own hosts."""
    try:
        parts = urllib.parse.urlsplit(url or "")
    except ValueError:
        return None
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not host:
        return None
    if any(host == h or host.endswith("." + h) for h in hosts):
        return url
    return None


def _result(key: str, label: str, group: str, query: str, search_url: str | None) -> dict:
    return {"key": key, "label": label, "group": group, "status": "unknown", "query": query,
            "search_url": search_url, "hits": [], "exact": False, "count": 0}


def _json(status, body):
    if status != 200:
        return None
    try:
        return json.loads(body or b"null")
    except (ValueError, UnicodeDecodeError):
        return None


def _fail(out: dict, status, err: str) -> dict:
    out["status"] = "unknown"
    if err:
        out["error"] = err
    elif status in (401, 403, 429):
        out["error"] = f"HTTP {status}: the source refused or rate-limited the search"
    elif status is not None:
        out["error"] = f"HTTP {status}"
    else:
        out["error"] = "no answer"
    return out


def _finish(out: dict, hits: list[dict], total: int | None = None) -> dict:
    hits.sort(key=lambda h: not h["exact"])
    out["status"] = "ok"
    out["hits"] = hits[:MAX_HITS]
    out["count"] = total if isinstance(total, int) else len(hits)
    out["exact"] = any(h["exact"] for h in hits)
    return out


def post_json(url: str, payload: dict, headers: dict | None = None, timeout: float = TIMEOUT):
    """POST JSON with extra headers. Returns (status, body, error)."""
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST", headers={
        "Content-Type": "application/json", "User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(), ""
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read(), ""
        except Exception:
            return e.code, b"", ""
    except Exception as e:
        return None, b"", f"{type(e).__name__}: {e}"


# ---------- code and package registries ----------

def github_repos(name: str, compact: str) -> dict:
    q = f"{name} in:name"
    out = _result("github", "GitHub repositories", "code", q,
                  "https://github.com/search?type=repositories&q=" + urllib.parse.quote(name))
    st, body, err = http_get("https://api.github.com/search/repositories?" + urllib.parse.urlencode(
        {"q": q, "per_page": "20", "sort": "stars"}), TIMEOUT, {"Accept": "application/vnd.github+json"})
    data = _json(st, body)
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        return _fail(out, st, err)
    hits = []
    for it in data["items"]:
        repo = str(it.get("name") or "")
        hits.append({"title": str(it.get("full_name") or repo),
                     "url": safe_url(it.get("html_url"), "github.com"),
                     "detail": f"{int(it.get('stargazers_count') or 0)} stars",
                     "stars": int(it.get("stargazers_count") or 0),
                     "exact": norm(repo) == compact})
    return _finish(out, hits, data.get("total_count"))


def github_account(name: str, compact: str) -> dict:
    out = _result("github_account", "GitHub user or organization", "code", compact,
                  f"https://github.com/{compact}")
    st, body, err = http_get(f"https://api.github.com/users/{compact}", TIMEOUT,
                             {"Accept": "application/vnd.github+json"})
    if st == 404:
        return _finish(out, [])
    data = _json(st, body)
    if not isinstance(data, dict) or not data.get("login"):
        return _fail(out, st, err)
    kind = "organization" if data.get("type") == "Organization" else "user"
    return _finish(out, [{"title": f"@{data['login']} ({kind})",
                          "url": safe_url(data.get("html_url"), "github.com"),
                          "detail": f"{int(data.get('public_repos') or 0)} public repositories",
                          "exact": norm(data["login"]) == compact}])


def npm(name: str, compact: str) -> dict:
    out = _result("npm", "npm packages", "code", name,
                  "https://www.npmjs.com/search?q=" + urllib.parse.quote(name))
    st, body, err = http_get("https://registry.npmjs.org/-/v1/search?" + urllib.parse.urlencode(
        {"text": name, "size": "20"}), TIMEOUT)
    data = _json(st, body)
    if not isinstance(data, dict) or not isinstance(data.get("objects"), list):
        return _fail(out, st, err)
    hits = []
    for o in data["objects"]:
        pkg = (o or {}).get("package") or {}
        pname = str(pkg.get("name") or "")
        base = pname.split("/")[-1]
        hits.append({"title": pname, "detail": str(pkg.get("description") or "")[:140],
                     "url": safe_url("https://www.npmjs.com/package/" + urllib.parse.quote(pname, safe="@/"),
                                     "npmjs.com"),
                     "exact": norm(base) == compact})
    return _finish(out, hits, data.get("total"))


def _exact_package(key: str, label: str, url: str, page: str, compact: str, host: str) -> dict:
    out = _result(key, label, "code", compact, page)
    st, body, err = http_get(url, TIMEOUT)
    if st == 404:
        return _finish(out, [])
    if st == 200:
        return _finish(out, [{"title": compact, "url": safe_url(page, host),
                              "detail": "A package with this exact name exists", "exact": True}])
    return _fail(out, st, err)


def pypi(name: str, compact: str) -> dict:
    return _exact_package("pypi", "PyPI (Python packages)", f"https://pypi.org/pypi/{compact}/json",
                          f"https://pypi.org/project/{compact}/", compact, "pypi.org")


def crates(name: str, compact: str) -> dict:
    return _exact_package("crates", "crates.io (Rust packages)", f"https://crates.io/api/v1/crates/{compact}",
                          f"https://crates.io/crates/{compact}", compact, "crates.io")


def wordpress(name: str, compact: str) -> dict:
    out = _result("wordpress", "WordPress plugins", "plugins", name,
                  "https://wordpress.org/plugins/search/" + urllib.parse.quote(name) + "/")
    st, body, err = http_get("https://api.wordpress.org/plugins/info/1.2/?" + urllib.parse.urlencode({
        "action": "query_plugins", "request[search]": name, "request[per_page]": "20",
        "request[fields][short_description]": "1"}), TIMEOUT)
    data = _json(st, body)
    if not isinstance(data, dict) or not isinstance(data.get("plugins"), list):
        return _fail(out, st, err)
    hits = []
    for p in data["plugins"]:
        title = re.sub(r"<[^>]+>", "", str(p.get("name") or ""))
        slug = str(p.get("slug") or "")
        hits.append({"title": title, "detail": str(p.get("short_description") or "")[:140],
                     "url": safe_url(f"https://wordpress.org/plugins/{urllib.parse.quote(slug)}/", "wordpress.org"),
                     "exact": norm(title) == compact or norm(slug) == compact
                     or norm(re.split(r"\s[-–—|:]\s|:", title)[0]) == compact})
    info = data.get("info") or {}
    return _finish(out, hits, info.get("results") if isinstance(info, dict) else None)


def vscode(name: str, compact: str) -> dict:
    out = _result("vscode", "VS Code extensions", "plugins", name,
                  "https://marketplace.visualstudio.com/search?target=VSCode&term=" + urllib.parse.quote(name))
    st, body, err = post_json(
        "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery",
        {"filters": [{"criteria": [{"filterType": 8, "value": "Microsoft.VisualStudio.Code"},
                                   {"filterType": 10, "value": name}],
                      "pageNumber": 1, "pageSize": 20, "sortBy": 0, "sortOrder": 0}],
         "flags": 914},
        {"Accept": "application/json;api-version=3.0-preview.1"})
    data = _json(st, body)
    try:
        exts = data["results"][0]["extensions"]
        assert isinstance(exts, list)
    except Exception:
        return _fail(out, st, err)
    hits = []
    for e in exts:
        pub = str(((e or {}).get("publisher") or {}).get("publisherName") or "")
        ext = str(e.get("extensionName") or "")
        disp = str(e.get("displayName") or ext)
        hits.append({"title": f"{disp} by {pub}" if pub else disp,
                     "url": safe_url("https://marketplace.visualstudio.com/items?itemName="
                                     + urllib.parse.quote(f"{pub}.{ext}"), "marketplace.visualstudio.com"),
                     "detail": str(e.get("shortDescription") or "")[:140],
                     "exact": compact in (norm(disp), norm(ext))})
    return _finish(out, hits)


# ---------- businesses and references ----------

def gleif(name: str, compact: str) -> dict:
    """Legal entities worldwide that hold an LEI (GLEIF's public API, no key)."""
    out = _result("gleif", "Registered companies worldwide (GLEIF)", "business", name,
                  "https://search.gleif.org/#/search/simpleSearch=" + urllib.parse.quote(name))
    st, body, err = http_get("https://api.gleif.org/api/v1/lei-records?" + urllib.parse.urlencode(
        {"filter[fulltext]": name, "page[size]": "20"}), TIMEOUT, {"Accept": "application/vnd.api+json"})
    data = _json(st, body)
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        return _fail(out, st, err)
    target = norm_entity(name)
    hits = []
    for rec in data["data"]:
        attrs = (rec or {}).get("attributes") or {}
        ent = attrs.get("entity") or {}
        legal = str(((ent.get("legalName") or {}).get("name")) or "")
        addr = ent.get("legalAddress") or {}
        where = ", ".join(x for x in [addr.get("city"), addr.get("region"), addr.get("country")] if x)
        lei = str(rec.get("id") or attrs.get("lei") or "")
        status = str(ent.get("status") or "").lower()
        hits.append({"title": legal, "detail": f"{where}{' · ' if where and status else ''}{status}",
                     "url": safe_url("https://search.gleif.org/#/record/" + urllib.parse.quote(lei), "gleif.org")
                     if lei else None,
                     "exact": bool(target) and norm_entity(legal) == target,
                     "active": status != "inactive"})
    total = ((data.get("meta") or {}).get("pagination") or {}).get("total")
    return _finish(out, hits, total)


def sec(name: str, compact: str) -> dict:
    """US public companies and filers (SEC EDGAR's company name lookup)."""
    out = _result("sec", "SEC filers (US companies)", "business", name,
                  "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company=" + urllib.parse.quote(name))
    contact = os.environ.get("NAMESIFT_CONTACT", "").strip() or "NameSift name screening"
    st, body, err = http_get("https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode(
        {"keysTyped": name}), TIMEOUT, {"User-Agent": contact})
    data = _json(st, body)
    try:
        rows = data["hits"]["hits"]
        assert isinstance(rows, list)
    except Exception:
        return _fail(out, st, err)
    target = norm_entity(name)
    hits = []
    for r in rows:
        src = (r or {}).get("_source") or {}
        ent = str(src.get("entity") or src.get("display_names", [""])[0] if isinstance(src, dict) else "")
        label = re.sub(r"\s*\(CIK[^)]*\)\s*$", "", ent).strip()
        cik = "".join(ch for ch in str(r.get("_id") or "") if ch.isdigit())
        hits.append({"title": label or ent, "detail": f"CIK {cik}" if cik else "",
                     "url": safe_url(f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}",
                                     "sec.gov") if cik else None,
                     "exact": bool(target) and norm_entity(label) == target})
    return _finish(out, hits)


def wikipedia(name: str, compact: str) -> dict:
    out = _result("wikipedia", "Wikipedia", "reference", name,
                  "https://en.wikipedia.org/w/index.php?search=" + urllib.parse.quote(name))
    st, body, err = http_get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "opensearch", "search": name, "limit": "10", "namespace": "0", "format": "json"}), TIMEOUT)
    data = _json(st, body)
    if not (isinstance(data, list) and len(data) >= 4 and isinstance(data[1], list)):
        return _fail(out, st, err)
    hits = []
    for title, url in zip(data[1], data[3]):
        base = re.sub(r"\s*\(.*\)\s*$", "", str(title))
        hits.append({"title": str(title), "url": safe_url(url, "wikipedia.org"), "detail": "",
                     "exact": norm(base) == compact})
    return _finish(out, hits)


# ---------- general web (keyed, budgeted) ----------

def web_search(name: str, compact: str, budget=None) -> dict:
    """Exact-phrase web search for businesses already using the name.

    Runs only with a Brave Search API key and only while the budget allows
    it. Without a key the result is "manual", with a link, never "clear"."""
    q = f'"{name}"'
    out = _result("web", "Web search", "web", q,
                  "https://www.google.com/search?q=" + urllib.parse.quote(q))
    if not search_key_present():
        out.update(status="manual", note="No web search key is set up, so the open web wasn't searched. "
                                         "Open the link to search it yourself.")
        return out
    if budget is not None and not budget.take_web(1):
        out.update(status="skipped", note="Skipped: this run's web search limit was reached.")
        return out
    st, body, err = http_get("https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode(
        {"q": q, "count": "10", "country": "us"}), TIMEOUT,
        {"Accept": "application/json", "X-Subscription-Token": os.environ.get(SEARCH_KEY_ENV, "").strip()})
    data = _json(st, body)
    try:
        rows = data["web"]["results"] if data.get("web") else []
        assert isinstance(rows, list)
    except Exception:
        return _fail(out, st, err)
    hits = []
    for r in rows:
        url = str(r.get("url") or "")
        if not url.startswith("https://"):
            continue
        title = re.sub(r"<[^>]+>", "", str(r.get("title") or ""))
        desc = re.sub(r"<[^>]+>", "", str(r.get("description") or ""))
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        hits.append({"title": title, "url": url, "detail": desc[:160],
                     "exact": compact in norm(host) or norm(title).startswith(compact)})
    return _finish(out, hits)


# ---------- places with no keyless search ----------

MANUAL = [
    ("producthunt", "Product Hunt", "launches", "https://www.producthunt.com/search?q={q}"),
    ("chrome", "Chrome Web Store", "plugins", "https://chromewebstore.google.com/search/{q}"),
    ("amazon", "Amazon", "marketplaces", "https://www.amazon.com/s?k={q}"),
    ("etsy", "Etsy", "marketplaces", "https://www.etsy.com/search?q={q}"),
    ("linkedin", "LinkedIn companies", "business", "https://www.linkedin.com/search/results/companies/?keywords={q}"),
    ("yelp", "Yelp local businesses", "business", "https://www.yelp.com/search?find_desc={q}"),
]


def manual_sources(name: str) -> list[dict]:
    q = urllib.parse.quote(name)
    out = []
    for key, label, group, tmpl in MANUAL:
        r = _result(key, label, group, name, tmpl.format(q=q))
        r.update(status="manual", note="No public search API without a key or sign-in. Not checked: open the link.")
        out.append(r)
    return out


KEYLESS = [github_repos, github_account, npm, pypi, crates, wordpress, vscode, gleif, sec, wikipedia]
