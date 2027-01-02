# BrandStorm web (v0.4) — namesift.jecigroup.co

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

## Live setup (Dec 18, 2026)

1. Vercel project `brandstorm`, domain `namesift.jecigroup.co`.
2. jecigroup.co DNS is at Namecheap: CNAMEs `namesift` and `brandstorm` point to
   the targets Vercel shows for each domain.
   `brandstorm.jecigroup.co` is the first address. It stays on the project: its pages
   redirect to the new one (`vercel.json`), while `/api/`, `/download/` and the older
   phone apps keep working there. `/move` hands what a browser saved there to the new
   address once (`web/move.js`).
3. Rate limit: `api/_common.py` allows 10 checks and 3 storms a minute
   per IP on each serverless instance. A Vercel firewall rule on
   `/api/*` is the stronger layer; the API refused to create one from
   here (permission), so it can be added in the Vercel dashboard.
4. The myCEO self-test endpoint used during the build was removed.
