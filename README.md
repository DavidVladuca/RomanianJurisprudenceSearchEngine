# JurisFilter — Romanian Jurisprudence Search

> Built for my mom, who is a lawyer and was wasting hours searching for jurisprudence across multiple fragmented websites.
> Mostly built through **vibecoding** with Claude Code and its subagents.

---

## What it does

JurisFilter searches three Romanian public jurisprudence sources simultaneously and displays the results in one place — sorted by date, deduplicated, with the original source link always preserved.

You type a term — e.g. `viol`, `furt`, `divorț`, `trafic de persoane` — and the app returns rulings, case files, and legal precedents from:

| Source | What it contains | Method |
|---|---|---|
| **rejust.ro** | Full-text court decisions | Selenium (Keycloak login) |
| **jurisprudenta.com** | Cases with court, document type, and title | Selenium (form submit) |
| **portal.just.ro** | Case files with subject, procedural stage, and parties | SOAP API |

Results are deduplicated (by URL and by title+date hash), sorted newest first, and capped at 20 / 40 / 60 / 100 results.

---

## How to use it

### First-time setup (once)

1. Install [Python](https://www.python.org/downloads/) — check **"Add Python to PATH"** during installation
2. Install [Google Chrome](https://www.google.com/chrome/) if you don't have it already

### Daily use

**Double-click `start.bat`** — the browser opens automatically with the app.

No terminal, no IDE, nothing else needed.

### rejust.ro credentials

Open `credentials.json` and fill in your rejust.ro account details:

```json
{
  "email": "your@email.com",
  "password": "yourpassword"
}
```

This file is git-ignored and will never be uploaded anywhere.

---

## Architecture

```
jurisprudence-filter/
│
├── app.py                    # Flask server — routes / and /cauta
├── search.py                 # Search + dedup logic for local sample data
│
├── rejust_scraper.py         # Selenium: Keycloak login → search → BeautifulSoup parse
├── jurisprudenta_scraper.py  # Selenium: JS form submit → BeautifulSoup parse
├── portal_just_scraper.py    # requests + SOAP → xml.etree parse (no browser needed)
│
├── cache.py                  # SQLite cache per (query, source), 24h TTL, requested_max tracking
│
├── templates/
│   └── index.html            # Full UI: CSS animations, Intersection Observer, scroll progress bar
│
├── data/
│   └── sample_docs.json      # Local test data
│
├── credentials.json          # rejust.ro email + password (git-ignored)
├── cache.db                  # Auto-generated SQLite cache (git-ignored)
│
└── start.bat                 # Launcher: installs deps, starts server, opens browser
```

### Search flow

```
User types "viol" and clicks Caută
    │
    ▼
app.py /cauta
    │
    ├─ For each selected source: check cache.db
    │       ├─ Cache valid (< 24h, fetched_max ≥ requested) → served instantly
    │       └─ Cache missing / expired → added to fetch queue
    │
    ├─ Fetch missing sources IN PARALLEL (ThreadPoolExecutor)
    │       ├─ rejust_scraper        → Chrome (Selenium)  ~15-30s
    │       ├─ jurisprudenta_scraper → Chrome (Selenium)  ~10s
    │       └─ portal_just_scraper   → HTTP SOAP request  ~2s
    │
    ├─ Merge → sort by date desc → dedup → slice to max_results
    │
    └─ Render index.html
```

### Caching

Results are stored in SQLite (`cache.db`) per `(query, source)` with a 24-hour TTL.

Smart invalidation logic:
- `requested_max` is stored with each fetch. If you asked for 20 and got 17, the cache accepts that 17 is everything the source has and won't re-fetch for the same request.
- If you ask for more than the previous `requested_max` (e.g. 20 → 40), it re-fetches automatically.
- The "Reîmprospătează" button forces a re-fetch regardless.
- A yellow warning appears when cached results are fewer than requested.

### Why Selenium for two sources?

- **rejust.ro** — Blazor WebAssembly app with Keycloak authentication, Cloudflare Turnstile bot protection, and AES-CBC encrypted requests. A real browser is the only viable access method.
- **jurisprudenta.com** — the search POST returns 500 from any HTTP client; it only works through a native browser form submission. Selenium handles both.
- **portal.just.ro** — exposes a public SOAP service (`portalquery.just.ro/query.asmx`), so no browser needed.

---

## Dependencies

```
flask
selenium        # browser automation (rejust.ro, jurisprudenta.com)
beautifulsoup4  # static HTML parsing
requests        # HTTP for portal.just.ro SOAP API
```

Chrome must be installed. Selenium Manager (bundled with Selenium 4.6+) downloads ChromeDriver automatically — no manual driver setup needed.

---

## Known limitations

- **rejust.ro** requires a free account. Without one, this source won't work.
- **jurisprudenta.com** has no working server-side keyword search; we filter client-side through their chronological listing — for rare terms, results may be sparse.
- **portal.just.ro** returns case metadata (case number, court, charges, parties), not the full text of decisions.
- New searches (cache miss) open 1-2 visible Chrome windows for ~30 seconds.
- Designed for single local user — not suitable for public deployment as-is.

---

## How it was built

This project was built through **vibecoding** — describing what I wanted in plain words, and [Claude Code](https://claude.ai/code) wrote and iteratively fixed the code using specialized subagents:

- `planner-agent` — planned each phase and broke work into tasks
- `implementation-agent` — wrote the actual code
- `tester-agent` — wrote and ran tests
- `code-reviewer-agent` — reviewed for correctness and simplicity

Each new source required live discovery scripts (opening a real browser, inspecting the DOM), iterative CSS selector debugging, and wait-logic tuning for Blazor / SharePoint rendering.

The code isn't perfect, but it works. My mom now has one place to search.

---

*Built with ❤ for a lawyer who deserved a better tool.*
