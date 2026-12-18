# Vendor: design

Status: approved 16 December 2026. Requirements: [requirements.md](requirements.md).

## Architecture

**Stack:** Python with FastAPI and PostgreSQL behind. React with TypeScript in front, built with Vite, styled with Tailwind, data loaded with TanStack Query. See decision 8.

One web service holds everything: FastAPI serves the API and the built React app. Sellers open it at `gabrielmayorga.dev/vendor`: Gabriel's personal site on Vercel forwards that path to Render, so the browser sees one address (decision 20). A scheduler on the internet wakes it three times a day to run the search.

```mermaid
flowchart LR
  S[Seller's browser] -->|HTTPS, session cookie| V[gabrielmayorga.dev/vendor, Vercel rewrite]
  V --> R
  C[cron-job.org, 3 times a day] -->|secret header| R
  subgraph R[Render, free web service]
    W[React app] --- A[FastAPI] --- J[Search job]
  end
  A --> D[(Neon PostgreSQL)]
  J --> D
  J --> X[DealNews, Siman, Walmart]
```

**The search job**

1. Read shop prices, once a day: about 49 pages, 2 seconds apart.
2. Read Amazon deals, each run.
3. Turn each title into a product key: brand, model, version, storage, size.
4. Match deals with shop products by that key.
5. Save results and what happened with each site.

Buy or Skip is not saved. It is calculated on each request, because it depends on the seller's money and own sales.

```
backend/app/   rule.py  matching.py  sources/  search.py  auth.py  models.py  api/
backend/tests/
frontend/src/  pages/  components/  api/
```

`rule.py` and `matching.py` are pure functions with no database or network, so the money logic is easy to test.

## Development

Everything is built and run on Gabriel's Windows PC (decision 10). The PC has Python, Node.js and PostgreSQL 17, installed directly. `python run.py dev` starts the API and the screens against that database. Local passwords and the database address live in `.env`, which git ignores. CI checks every pull request with its own empty PostgreSQL. Render and Neon only run the live app.

## Data model

| Table | Holds | Who sees it |
|---|---|---|
| `account` | username, password hash, is_admin, disabled, money_usd, failed logins and when they started, locked until | Own row. Admin sees the list, without money |
| `session` | hash of the token, account, expiry | Nobody |
| `settings` | shipping, phone fee, margins, exchange rate. One row | All read, admin edits |
| `product` | key, name, brand, category, is_phone, weight, weight_source | All |
| `deal` | product, price, usual price, link, image, posted, ends | All |
| `shop_item` | shop, title, price, in stock, link, last seen | All |
| `match` | product, shop_item, rejected | All |
| `typed_price` | product, price, where seen, date typed, account | All, without the account |
| `purchase` | account, product, quantity, paid, shipping, expected profit, date. Money per unit | Owner only |
| `sale` | purchase, price, exchange rate, cost of the sale, date. One row per unit | Owner only |
| `source_run` | site, start, end, ok, count, message | All |

Prices belong to a `product`, not to a deal. Deals expire and come back, and a price someone typed should survive that.

Money uses decimals, never floats. Dates are stored in UTC and shown in Managua time.

## API

Everything is JSON under `/api`. Everything except login, the search trigger and `GET /health` needs a session. `/health` only says whether the API and the database answer, and the wake-up and Render's checks need it open.

| Method and path | Does |
|---|---|
| `POST /login`, `POST /logout` | Start and end a session |
| `GET /me`, `PATCH /me` | Read own account. Change money or password |
| `GET /finds` | Products to buy, with prices, maximum and profit |
| `GET /price-checks` | Up to 20 prices to look up, with the price needed |
| `POST /products/{id}/prices` | Add a typed price. Returns the new answer |
| `DELETE /prices/{id}` | Delete a price you typed |
| `PATCH /products/{id}` | Correct the weight |
| `POST /products/{id}/matches/{item_id}/reject` | Mark a match as wrong |
| `GET /products/{id}/listing` | Spanish text for Marketplace |
| `GET /purchases`, `POST /purchases`, `DELETE /purchases/{id}` | Own purchases |
| `POST /purchases/{id}/sales`, `DELETE /sales/{id}` | Own sales |
| `GET /sources` | Last result of each site |
| `GET /settings`, `PATCH /settings` | Shared settings. Admin edits |
| `GET /accounts`, `POST /accounts`, `PATCH /accounts/{id}` | Admin only: create, reset password, disable |
| `POST /search/run` | Start a search if one is due. Needs the secret header. Answers 202 at once |

Example, `GET /finds`:

```json
{"items": [{"product_id": 12, "name": "JBL Charge 6", "amazon_usd": "99.00",
  "shipping_usd": "8.40", "weight_lb": "1.20", "weight_source": "estimate",
  "max_usd": "119.82", "sell_nio": "5980.00", "profit_usd": "52.88",
  "deal_url": "https://...", "prices": [{"source": "Siman", "price_nio": "6500.00",
  "seen_on": "2026-12-16", "url": "https://...", "shop_item_id": 88}]}]}
```

Errors always look like `{"code": "price_looks_wrong", "message": "..."}`. The screen turns the code into Spanish.

## Login

- The admin creates accounts. The first admin is created with a command, not a web page.
- Passwords are hashed with Argon2.
- The browser gets a random token in a cookie that scripts cannot read (`HttpOnly`, `Secure`, `SameSite=Lax`). The database stores only its hash. Sessions last 30 days.
- Disabling an account or resetting its password deletes its sessions.
- Every query on private tables takes the account from the session, never from the request. Another seller's ID answers 404.

## Error cases

| What happens | What Vendor does |
|---|---|
| A site blocks us, is down or changes format | Keeps the old prices with their dates, updates the others, names the site on screen |
| A site answers with zero products | Treats it as a failure. Never deletes prices because of it |
| The search stops halfway | Keeps what was saved. The next run starts again |
| Two searches start together | A database lock lets only one run |
| Render is asleep | The page takes about a minute. The scheduler calls twice, 3 minutes apart: the first call wakes it |
| A typed price is under 60% of the Amazon price | Asks for confirmation. It is usually a typo or a copy |
| A deal ended before its date | The seller sees it on Amazon. Vendor always shows when the price was read |
| A title is ambiguous | No match. A missed find costs nothing, and a wrong one costs money |

## Security risks

| Risk | Answer |
|---|---|
| The repo is public | No secrets, real accounts or real sales in it. Secrets live in Render. Secret scanning in CI blocks a push that has one |
| One seller reads another's data | Account taken from the session, plus a test for every private endpoint |
| Guessing passwords | Lock for 15 minutes after 10 failures. Same message for a wrong user or password |
| Someone locks a seller out on purpose | Accepted for version 1. It lasts 15 minutes |
| Bad text or links from the sites | React escapes text. Only `https://` links are kept |
| Requests forged by another site | `SameSite` cookie, and the server checks the `Origin` header on every change |
| Someone triggers the search | Secret header, and it only runs if one is due |
| Losing the database | Neon's free plan can only go back 6 hours. See decision 3 |

## Decisions

### 1. Where the app runs

| Option | For | Against |
|---|---|---|
| **A. One Render service for API and React** | One address, one deploy, simple cookies | Sleeps after 15 minutes, a minute to wake |
| B. React on a static host, API on Render | The first screen opens at once | Two addresses: login cookies get blocked by some browsers |

**Pick: A.** Waking up is annoying, but broken logins are worse. Since decision 20, sellers reach it through a rewrite at `gabrielmayorga.dev/vendor`, which keeps one address in the browser. Render says not to use free services for production, and its terms don't clearly say yes or no to business use. If that becomes a problem, the app is one Docker image and can move in an afternoon.

### 2. What runs the search

| Option | For | Against |
|---|---|---|
| A. GitHub Actions on a schedule | Already tested, the shops accept it | [GitHub's terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features) limit its runners to building, testing and publishing the project |
| **B. Render, woken by cron-job.org** | Inside the rules, one place for all code | Not tested: the shops may treat Render's address differently |

**Pick: B.** The first task is to repeat the source test from Render. If a shop blocks it, the fallback is a small script on a family PC.

### 3. Database

| Option | For | Against |
|---|---|---|
| **A. Neon free** | No end date, 1 GB, wakes by itself | Only 6 hours of history |
| B. Supabase free | Has more features | Pauses after a quiet week, and someone must resume it by hand |

**Pick: A.** Render's own free database is out, because it is deleted after about 44 days. For development, PostgreSQL runs on Gabriel's PC (decision 10). Gabriel runs `python run.py backup` once a month and keeps the file. It is not stored on GitHub, because the repo is public.

### 4. Sessions

| Option | For | Against |
|---|---|---|
| **A. Session in the database** | Disabling an account works at once | One small query per request |
| B. JWT | No query | A disabled account keeps access until its token expires |

**Pick: A.** The requirement says immediately.

### 5. Keeping sellers apart

| Option | For | Against |
|---|---|---|
| **A. Filter in the code, with a test per endpoint** | Simple to read and debug | A forgotten filter leaks data |
| B. Row-level security in PostgreSQL | The database enforces it | More setup, and harder to debug |

**Pick: A** for a few relatives. If strangers ever get accounts, move to B.

### 6. Types shared by API and screen

| Option | For | Against |
|---|---|---|
| **A. Generate TypeScript from FastAPI's schema** | A changed field breaks the build, not the app | One more tool |
| B. Write them by hand | No tool | They drift apart |

**Pick: A.**

## Dependencies

Beyond the agreed stack:

| Package | Why |
|---|---|
| `httpx` | Reads the sites |
| `alembic` | Changes the database without losing data |
| `sqlalchemy` | Alembic needs it. Also describes the tables in `models.py` |
| `argon2-cffi` | Password hashing |
| `psycopg` | PostgreSQL driver |
| `react`, `react-dom` | Builds every screen |
| `react-router-dom` | Moves between screens |
| `pytest`, `ruff`, `mypy` | Tests, linting and types in Python |
| `pip-audit` | Known security problems in Python packages |
| `vitest`, `oxlint`, `openapi-typescript` | Tests, linting and types in TypeScript |
| `gitleaks` | Secrets in the repo. A program, not a package: CI downloads it. See decision 9 |

## Small additions

Not in the requirements, but needed:

1. Deleting your own purchase, sale or typed price, to fix mistakes.
2. Asking for confirmation when a typed price looks too low.
3. The monthly backup command.

## Screens

| Screen | Shows |
|---|---|
| Comprar | What to buy, most profit first. Tap one for its prices, costs and listing text |
| Precios | Up to 20 prices to look up, with a field to type each one |
| Mis compras | Purchases and sales, with real profit next to expected profit |
| Cuenta | Money available, password |
| Administrar | Accounts and shared settings. Admin only |

**Look**, from the second dark redesign (decision 031):

| Use | Value |
|---|---|
| Background, panels, raised, lines | `#141517`, `#1c1e21`, `#24272b`, `#2e3136` |
| Text, quiet text, cost | `#f3f1ea`, `#9b9fa7`, `#5b5f66` |
| Main color: main actions, the open screen, focus, and money earned | `#ffd23f`, with `#141517` text on it |
| Typeface | Archivo (variable). Headings at its widest width, bold. Normal text at 16 px, digits of equal width |
| Corners | Rounded: 0.75 rem on buttons and fields, 1.25 rem on panels |
| Logo | One yellow stroke (`frontend/public/favicon.svg`, and `Logo` in `Wordmark.tsx`) |
| Icons | Lucide, as a quiet aid next to words, never instead of them |

- Each product has one line: grey for what it costs, yellow for the profit. Solid yellow means two or more local prices. Striped means only one.
- One column of thin lines on a phone. Wide screens get up to 72 rem, and an open product shows its details in two columns. Details open under the product.
- Buttons are at least 44 px tall. Color never carries meaning alone: profit always says "Ganás" or "Ganancia".
- Someone who is not logged in sees the home page first: what Vendor does, a worked example, the steps, screenshots of the app and the buying rule. Its motion runs once and stops for anyone who asks for less motion.
- Left out from the redesign: orders, the budget sentence and the "almost" list.
