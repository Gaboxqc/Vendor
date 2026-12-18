# Vendor

**Find Amazon tech deals that are worth reselling in Nicaragua.**

[![CI](https://github.com/Gaboxqc/Vendor/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Gaboxqc/Vendor/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React + TypeScript](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Live at **[gabrielmayorga.dev/vendor](https://www.gabrielmayorga.dev/vendor)** (accounts are by invitation).

---

## Why

Buying tech on Amazon and selling it in Nicaragua only pays when the local price covers shipping and still leaves a profit. Finding a discount is easy. Knowing what the same product sells for locally is the hard part, and checking by hand takes hours.

Vendor does that work on its own. Three times a day it reads Amazon deals and the prices in local shops, matches the exact same product on both sides, and tells each seller one of three things:

| Answer | Meaning |
|---|---|
| **Buy** | Amazon's price is at or under the maximum worth paying |
| **Skip** | It costs more than that |
| **Price needed** | No local price counts yet, so the seller is asked to check one |

## Screenshots

<p align="center">
  <img src="docs/screenshots/comprar-desktop.jpg" alt="The Comprar screen on a desktop, listing products by profit with the price breakdown of one of them" width="560">
  &nbsp;
  <img src="docs/screenshots/comprar-360-list.jpg" alt="The Comprar screen on a 360 px phone" width="180">
  &nbsp;
  <img src="docs/screenshots/comprar-360-details.jpg" alt="The price breakdown of one product on a phone" width="180">
</p>

The Comprar screen lists what is worth buying now, highest profit first, with every price behind the answer one tap away. The seller-facing app is in Spanish.

## The buying rule

| Value | Amount |
|---|---|
| Shipping | $7 per lb, or a flat $35 for any phone |
| Profit wanted | 25% of the money spent, and at least $15 |
| Selling price | 8% under the cheapest local price that counts (new, 30 days old or less) |
| Cost of a sale | $3 |

```
maximum price = min( (selling price − $3) ÷ 1.25 , selling price − $18 ) − shipping
```

Example: a $99 product weighing 1.2 lb, with a cheapest local price of C$6,500, gives a maximum of **$119.82** and a profit of **$52.88**, so the answer is Buy.

The rule lives only in [`backend/app/rule.py`](backend/app/rule.py), a pure function with no database or network access. Money is always `Decimal`, never a float.

## How it works

Vendor has three parts, laid out like StatPitch (decision 032). Sellers only ever talk to the first two, which are always awake, so the screens open in seconds. The search engine can sleep between runs, because nobody waits for it.

```mermaid
flowchart LR
  S[Seller's browser] -->|HTTPS| V[gabrielmayorga.dev/vendor]
  V -->|screens| F[Vercel: React app]
  V -->|/vendor/api, session cookie| A[Gabox API on Vercel: /vendor section]
  A --> D[(PostgreSQL: vendor_ tables)]
  C[cron-job.org, 3 times a day] -->|secret header| R[Render: search engine]
  R -->|reads| X[DealNews, Siman, Walmart]
  R -->|pushes results, secret header| A
```

| Part | Where | What it does |
|---|---|---|
| Screens | Vercel, built from `frontend/` | The React app at gabrielmayorga.dev/vendor |
| Data | The `/vendor` section of the Gabox API ([`gabox-api`](https://github.com/Gaboxqc/gabox-api)) | Accounts and logins, prices, purchases and sales, matching, and the Buy or Skip answer |
| Search | Render, from this repo's `backend/` | Reads the sites and sends what it read to the API |

The personal site forwards `/vendor/api/...` to the Gabox API and everything else under `/vendor` to the screens, so the browser only sees `gabrielmayorga.dev` and the login cookie stays first-party.

A search runs at 7:00, 13:00 and 19:00 Managua time:

1. cron-job.org wakes the engine on Render and starts a search.
2. The engine asks the API which sites are due. Siman and Walmart are read once a day, politely (robots.txt respected, pauses between pages). DealNews is read on every run.
3. The engine sends each site's result to the API on its own. A site that fails is reported as failed, and its last good prices are kept.
4. The API turns every title into a product key (brand, model, version, storage and size) and matches deals with shop products by that key. An unclear match is no match, so AirPods Pro 3 never match AirPods 3 or a case.

> **Moving now.** Until task 32 is done, the live app still runs as one Render service that serves the screens and the API together. See Group 7 in [`tasks.md`](tasks.md).

Buy or Skip is never stored. It is worked out on each request, because it depends on each seller's money and their own past sales.

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python 3.12+, FastAPI, SQLAlchemy, Alembic, Argon2 |
| Database | PostgreSQL 17 (local), the Gabox API's PostgreSQL (live) |
| Frontend | React, TypeScript, Vite, Tailwind CSS v4, TanStack Query |
| Types | TypeScript types generated from the FastAPI schema |
| Quality | pytest, Vitest, Testing Library, Ruff, strict mypy, oxlint, pip-audit, npm audit, gitleaks |
| Hosting | Screens and data on Vercel (the data in the Gabox API), the search engine as Docker on Render, scheduled by cron-job.org |

## Getting started

You need **Python 3.12+**, **Node.js 20.19+ or 22.12+** and **PostgreSQL 17**. Every command goes through one script, `run.py`, which works the same on Windows and Linux.

```bash
git clone https://github.com/Gaboxqc/Vendor.git
cd Vendor

# 1. Backend dependencies
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cd ..

# 2. Frontend dependencies
cd frontend && npm install && cd ..

# 3. Settings: copy the example and add your PostgreSQL admin password
cp .env.example .env

# 4. Run it
python run.py dev
```

The first `python run.py dev` creates the `vendor` database user and the `vendor` and `vendor_test` databases, writes their addresses into `.env`, applies the migrations, and starts the API at http://localhost:8000 and the screens at http://localhost:5173. Then create your first account:

```bash
python run.py admin <username>
```

`.env` is ignored by git. Passwords and secrets never go into the repository.

### Commands

| Command | Does |
|---|---|
| `python run.py dev` | Runs the API and the screens against the local database |
| `python run.py test` | Runs the backend and frontend tests |
| `python run.py check` | Runs everything CI runs: tests, linting, types, migrations, dependency audits and the secret scan |
| `python run.py types` | Regenerates `frontend/src/api/schema.d.ts` from the API |
| `python run.py migration "what changed"` | Creates a database migration from `backend/app/models.py` |
| `python run.py admin <username>` | Creates the first admin account, asking for its password |

More detail is in [`backend/README.md`](backend/README.md) and [`frontend/README.md`](frontend/README.md).

## Project layout

```
backend/
  app/
    rule.py          the buying rule (pure)
    matching.py      title → product key, and matching (pure)
    sources/         DealNews, Siman and Walmart readers
    search.py        the search job
    accounts.py      accounts, sessions and lockout
    api/             FastAPI routes
    models.py        database tables
  migrations/        Alembic migrations
  tests/             pytest, with saved real pages as test data
frontend/
  src/
    pages/           Comprar, Login
    components/
    api/             generated types and the API client
decisions/           one short record per important decision
requirements.md      what Vendor must do, with acceptance checks
design.md            architecture, data model, API and screens
tasks.md             the build plan, one task per pull request
run.py               every project command
Dockerfile           the search engine image deployed to Render
```

## Quality and security

- **CI on every pull request.** The `check` job runs the full `python run.py check` against a throwaway PostgreSQL, including building the database from the migrations, rolling it back and building it again.
- **Protected `main`.** Changes land only through a pull request with a green `check`, and Render deploys only after CI passes.
- **Strict types on both sides.** mypy in strict mode, and TypeScript types generated from the API, so CI fails if the screens and the API disagree.
- **Private by design.** Passwords are hashed with Argon2, sessions are stored only as hashes, repeated failed logins lock the account, and every private endpoint has a test proving that another account gets a 404.
- **Real data in tests.** Matching is tested on more than 40 pairs of real product titles with zero wrong matches allowed, and the site readers on saved real pages.

## Status

Vendor is built in small groups of tasks, each one reviewed before the next begins. See [`tasks.md`](tasks.md) for the full plan.

| Area | Status |
|---|---|
| Setup, CI, database, first deploy | ✅ Done |
| Buying rule, matching, site readers, search job, API | ✅ Done |
| Comprar screen | ✅ Done |
| Accounts, login screen and lockout | ✅ Done |
| Search schedule | 🔄 Running, first full day under watch |
| Cuenta and Administrar screens | ✅ Done |
| Precios: prices typed by sellers, fixing weights and matches | ✅ Done |
| Mis compras: purchases, sales and real profit | ✅ Done |
| Marketplace listing text and backups | ✅ Done |
| Full check of every requirement and risk ([`docs/verification.md`](docs/verification.md)) | 🔄 Three live checks left |
| Move to Vercel and the Gabox API ([decision 032](decisions/032-screens-on-vercel-data-in-gabox-api.md)) | 🔄 In progress |
| Trying it with family (Checkpoint B) | ⏳ Next |

## Documentation

- [`requirements.md`](requirements.md): the problem, users, buying rule and user stories
- [`design.md`](design.md): architecture, data model, API, screens and risks
- [`tasks.md`](tasks.md): the build plan
- [`decisions/`](decisions/): why each important choice was made, from scope and hosting to matching and the move to Vercel
- [`AGENTS.md`](AGENTS.md): conventions for anyone working on the code

## License

[MIT](LICENSE) © 2026 Gabriel Mayorga
