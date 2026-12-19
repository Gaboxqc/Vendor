# Vendor: tasks

Status: approved 16 December 2026.

**How we work:** one task, one branch, one pull request. A task is finished only when its check passes and CI is green. Claude stops after each group and waits for approval.

## Group 0: find out if the plan works

- [x] **1. Repeat the source test from Render.** Throwaway code.
  Done when: the log shows products from Siman and Walmart and deals from DealNews. If one is blocked, stop and change decision 004 before anything else.

## Group 1: setup and CI

- [x] **2. Backend skeleton.** FastAPI with `GET /api/health`, `pytest`, `ruff`, strict `mypy`.
  Done when: all four run with one command each and pass.
- [x] **3. React frontend skeleton.** React with TypeScript on Vite, Tailwind v4, TanStack Query, `vitest`, `oxlint`, and the dark look.
  Done when: one page shows the answer from `/api/health` in the approved colors and typeface.
- [x] **4. CI on GitHub.** Tests, linting, types, dependencies (`pip-audit`, `npm audit`) and secrets (`gitleaks`).
  Done when: a pull request with a failing test, a type error or a fake secret turns red, and `main` refuses it.
- [x] **5. Database and migrations.** PostgreSQL on Gabriel's PC for development, Alembic.
  Done when: `python run.py dev` runs on the PC against its database, and CI builds an empty database from the migrations, goes back, and builds it again.
- [x] **6. First deploy.** One Docker image on Render, connected to Neon.
  Done when: the public address shows the page, says the database answers, and only updates after CI passes.

## Group 2: first feature, Comprar

- [x] **7. The buying rule.** `rule.py`, no database.
  Done when: the three examples in `requirements.md` pass, plus a price exactly at the maximum (Buy) and one cent over (Skip).
- [x] **8. Matching.** `matching.py`, no database.
  Done when: at least 40 pairs of real titles give the right answer, with zero wrong matches.
- [x] **9. Read DealNews.** Respects robots.txt and waits between pages.
  Done when: a saved real page gives the right title, price, usual price and end date, and a broken page gives a clear error.
- [x] **10. Read Siman and Walmart.** Same rules.
  Done when: saved real pages give the right prices, and products out of stock are left out.
- [x] **11. The search job.** Tables, saving and matching.
  Done when: tests prove that a failing site keeps its old prices, zero products counts as a failure, and two searches cannot run together.
- [x] **12. API.** `POST /search/run`, `GET /finds`, `GET /sources`.
  Done when: a search without the secret is refused, and `/finds` returns the first example with $119.82 and $52.88.
- [x] **13. Comprar screen.** A React screen, with types generated from the API.
  Done when: it works at 360 px and on a desktop, and shows loading, waking up, empty and failed states in Spanish.
- [ ] **14. Schedule.** cron-job.org wakes the search three times a day.
  Done when: three searches finish in one day with nobody touching anything.

**Checkpoint A, with real data.** Gabriel checks 20 real matches by hand. We continue only if at most 1 is wrong. If nothing is worth buying after 3 days, we stop and look at the sources, not at the screens.

  Status, 17 December 2026: 7 of 20 checked, all 7 right (a different color of the same product counts as the same product). One search finds only about 7 matches, so the other 13 are checked as the schedule finds them. Gabriel approved starting Group 3 meanwhile. If 2 of the 20 turn out wrong, we stop and fix matching before going further.

## Group 3: accounts

- [x] **15. Accounts and sessions.** Tables, Argon2, login and logout, and a command for the first admin.
  Done when: every endpoint except login and the search trigger answers 401 without a session.
- [x] **16. Login screen and lockout.**
  Done when: the tenth wrong password blocks the account for 15 minutes, and a wrong user and a wrong password look the same.
- [x] **17. Cuenta.** Money available and password.
  Done when: lowering the money to $50 removes everything that costs more from Comprar.
- [x] **18. Administrar.** Create, reset, disable, and shared settings.
  Done when: a seller gets 403 on all of it, and disabling an account ends its session at once.

## Group 4: Precios

- [x] **19. Typed prices.** Table, `/price-checks`, add and delete.
  Done when: a price typed by one account changes the answer for another, and nobody can see who typed it.
- [x] **20. Precios screen.**
  Done when: typing a price shows the answer without reloading, and a price that looks too low asks for confirmation.
- [x] **21. Fix mistakes.** Correct a weight, reject a match.
  Done when: a rejected match is still rejected after the next search.

## Group 5: Mis compras

- [x] **22. Purchases and sales.** Tables and API.
  Done when: tests with two accounts prove that each endpoint answers 404 for the other one's data.
- [x] **23. Mis compras screen.**
  Done when: a purchase and its sale show expected and real profit, and both can be deleted.
- [x] **24. Learn from own sales.**
  Done when: a seller's last sale price changes the maximum for them and for nobody else.

## Group 6: finish

- [x] **25. Listing text.** Spanish, editable, copied with one tap.
  Done when: the pasted text on Marketplace needs no fixes.
- [x] **26. Backup.** `python run.py backup` and the steps to restore.
  Done when: a backup is restored into an empty database and the app works with it.
- [ ] **27. Full check.** Every box in `requirements.md`, and every risk in `design.md`.
  Done when: each one has a test or a note saying how it was checked.

**Checkpoint B, with family.** A relative logs in, finds a product, adds a price and records a purchase without help. Whatever confuses them gets fixed before version 1 is called done.

## Group 7: move to Vercel and the Gabox API (decision 032)

- [x] **28. Decision.** Write decision 032 and this group.
  Done when: Gabriel approves the plan.
- [x] **29. Data in the Gabox API.** A `/vendor` section in `gabox-api` with Vendor's tables, logins and screen endpoints, and the two engine endpoints. Then a one-time copy of the live rows.
  Done when: the API's tests cover every endpoint the screens call, and the copied accounts can log in.
- [x] **30. Search only on Render.** Render reads the sites and sends results to the API. No database, no screens.
  Done when: a live search shows new deals in the API.
- [ ] **31. Screens on Vercel.** A Vercel project built from `frontend/`.
  Done when: the screens load from Vercel and log in through the API.
- [ ] **32. Switch over.** Point the personal site's `/vendor` rewrites at Vercel and the API, check everything live, then remove the old API code from this repo.
  Done when: a seller opens Vendor after a quiet hour and sees results in a few seconds.

## What only Gabriel can do

| When | What |
|---|---|
| Done | Render web service connected to this repo. It fails to deploy until task 1 adds a `Dockerfile` |
| Before task 2 | Install Git, Python and Node on the PC |
| Done | Install Node.js and PostgreSQL 17 on the PC, for local development (decision 010) |
| Task 4 | Turn on protection for `main` on GitHub |
| Done | Create a Neon database and paste its address into Render's settings |
| Task 6 | In Render, set Auto-Deploy to "After CI Checks Pass" and the health check path to `/api/health` |
| Done | Add `SEARCH_SECRET` in Render's settings: a long random value, the same one cron-job.org will send in the `X-Search-Secret` header |
| Done | Create a cron-job.org account |
| Task 14 | Set up the cron-job.org job as in "The search schedule" in `backend/README.md` |
| After task 26 | Copy the database address from Render into `.env` as `LIVE_DATABASE_URL`, then run `python run.py backup` once a month and keep the file private |

Passwords, database addresses and secrets go straight into Render, or into `.env` on the PC. Never in the chat, never in the repo.
