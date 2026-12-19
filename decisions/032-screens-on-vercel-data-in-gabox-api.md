# 032: Screens on Vercel, data in the Gabox API, search on Render

18 December 2026

Replaces decisions 003 and 020. Its "Login cookie" part is changed by decision 033.

**Why.** A seller who opens Vendor after a quiet hour waits about a minute while Render's free server wakes up. Nobody should wait for the search engine just to read saved results. Gabriel asked for the layout StatPitch already uses.

**The three parts.**

| Part | Where | What it does |
|---|---|---|
| Screens | A Vercel project built from `frontend/` in this repo | The React app, at `gabrielmayorga.dev/vendor` through the personal site's rewrite |
| Data | A `/vendor` section of the Gabox API (`api.gabrielmayorga.dev`, repo `gabox-api`) | Accounts, sessions and lockout, the rule settings, typed prices, purchases and sales, products, deals, shop items, matches, site status, and the Buy or Skip answer |
| Search | The Render service, cut down to the search alone | Reads DealNews, Siman and Walmart and sends what it read to the API |

**Render pushes, the API saves.** StatPitch's API pulls from its Render engine. Vendor's search takes minutes, longer than a serverless call may run, so Render pushes instead:

1. cron-job.org calls Render 3 times a day as before (decision 017). Nobody waits on it.
2. Render asks the API which sites are due (`GET /vendor/engine/due`), so shops are still read about once a day and two searches never overlap.
3. Render sends each site's result on its own (`POST /vendor/engine/results`), with the `X-Search-Secret` header compared in constant time. A failed site is sent as a failure, and its saved rows stay as they are.
4. The API saves each site and matches products by key. Matching moves into the API because it needs the matches sellers rejected (task 21).

Render has no database any more. Its only setting besides the port is the secret and the API address.

**Tables.** Vendor's tables move into the Gabox API database with a `vendor_` prefix, like `portfolio_` and `statpitch_`. Alembic in `gabox-api` owns them. The existing rows are copied once from Vendor's Neon database, after a backup (task 26), and that database is deleted only after a week of the new setup working.

**Login cookie.** The screens keep calling `/vendor/api/...`. The personal site forwards `/vendor/api/:path*` to `https://api.gabrielmayorga.dev/vendor/:path*` and every other `/vendor` path to the screens' Vercel project. The browser only sees `gabrielmayorga.dev`, so the cookie stays first-party with path `/vendor`, the same-site check still works, and no CORS setting is needed. The cookie gets its own name, so it never meets the Gabox admin or StatPitch cookies.

**What stays the same.** The rule (`rule.py`) moves as it is, money stays `Decimal`, and Buy or Skip is still worked out on each request. The screens, their base path `/vendor/` and their retry on 502, 503 and 504 do not change.

**Accepted costs.**
- Two repos now hold Vendor's code: this one (screens and search) and `gabox-api` (data).
- Vercel's free plan is for non-commercial use. Gabriel accepted this on 18 December 2026.
- The API's tests run on SQLite, while Vendor's ran on PostgreSQL. The parts that need PostgreSQL, like the search lock, are replaced by plain rows that SQLite can test.

**Built, 19 December 2026.** gabox-api PR 46 holds the data. In this repo the screens got `frontend/vercel.json`, and `backend/` became the engine alone: the trigger `POST /api/search/run` that cron-job.org already calls, the site readers, and `search.py`, which starts a search with the API and sends each site. Accounts, matching, the rule, the models and the migrations left this repo. `python run.py types` now reads the schema from `https://api.gabrielmayorga.dev/vendor/openapi.json`, so CI fails when the screens and the live API disagree. `python run.py backup` saves only the `vendor_...` tables.
