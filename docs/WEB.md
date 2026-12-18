# BrandStorm web (v0.4) — brandstorm.jecigroup.co

The web version runs on Vercel as static files plus two Python
serverless functions. It reuses the same stdlib-only core as the CLI
and Hermes plugin; nothing is forked.

| Path | What it is |
|---|---|
| `web/index.html` | The app: **Check a name** (default) and **Storm new names** |
| `api/check.py` | `POST /api/check` — one name, all four tiers |
| `api/storm.py` | `POST /api/storm` — up to 24 generated names, cleared |
| `api/_common.py` | Shared JSON helpers (underscore = not a function) |
| `vercel.json` / `.vercelignore` | Function limits, `/` rewrite, what ships |

## Check a name (new in v0.4)

- **USPTO:** live marks in **every** class, searched under each
  spelling (`myCEO` → `myCEO`, `my CEO`), merged by serial. Classes the
  user picks are flagged; an exact live mark in one of them is a
  *Likely conflict*. Each match links to its USPTO TSDR record.
- **States:** NY, CO, OR, CT and PA have keyless open-data registries
  (`brandstorm/clearance/state_open.py`), searched live. NY and OR list
  active entities only, and the result says so. Every other state gets
  its official search link. There is no national entity registry; the
  page says USPTO is the national check.
- **Domains:** .com .co .ai .app .io by DNS (not a registrar answer).
- **Handles:** `@name`, `@namehq`, `@getname` on the live platforms.

## Rules carried over

- A tier that doesn't answer is shown as **No answer**, never clear.
- Every result carries the disclaimer: information, not legal advice
  or a trademark clearance.
- Searches are POST bodies, never URLs, and nothing is stored, so no
  one at BrandStorm can see or front-run what was searched. The public
  services that answer the checks do see the name; the footer says so.
- No registrations, purchases or filings of any kind.

## Before it goes live

1. Vercel project `brandstorm` → add domain `brandstorm.jecigroup.co`.
2. At the registrar for jecigroup.co (Namecheap DNS), add the CNAME
   Vercel shows (normally `cname.vercel-dns.com`).
3. Add a rate limit (Vercel firewall rule on `/api/*`) so one visitor
   can't hammer USPTO through us.
4. Merge `web-v0.4` to `main`.
