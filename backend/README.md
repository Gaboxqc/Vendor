# Vendor search engine

The FastAPI service on Render that reads DealNews, Siman and Walmart and sends what it read to the Gabox API (`decisions/032-screens-on-vercel-data-in-gabox-api.md`). It has no database and serves no screens. Needs Python 3.12 or newer.

## Set up once

From this `backend` folder:

```
python -m venv .venv
.venv\Scripts\activate        (Windows)
source .venv/bin/activate     (Linux or Mac)
pip install -e ".[dev]"
```

## Commands

| Does | Command | Run from |
|---|---|---|
| Starts the screens and the engine | `python run.py dev` | the top folder |
| Starts only the engine at http://localhost:8001/api/health | `uvicorn app.main:app --reload --port 8001` | `backend` |
| Everything CI runs | `python run.py check` | the top folder |
| Tests | `python run.py test` | the top folder |
| Linting | `ruff check .` | `backend` |
| Types (strict) | `mypy` | `backend` |
| Saves a copy of Vendor's live tables into `backups/` | `python run.py backup` | the top folder |

## Settings on Render

| Name | Value |
|---|---|
| `SEARCH_SECRET` | The same value as `VENDOR_SEARCH_SECRET` on the Gabox API, and the one cron-job.org sends |
| `VENDOR_API_URL` | Leave unset: the engine uses `https://api.gabrielmayorga.dev/vendor/api` |

The engine no longer needs `DATABASE_URL` or `PUBLIC_URL`. Render's health check path stays `/api/health`.

## Backup and restore

The database keeps only a few hours of history, so once a month Gabriel saves a copy of Vendor's live tables on the PC (decisions 030 and 032). Only the `vendor_...` tables are saved, not the Gabox API's other projects.

**Once:** copy the Gabox API's `DATABASE_URL` from Vercel's settings into `.env` as `LIVE_DATABASE_URL=...`. It never goes in the repo.

**Every month:** run `python run.py backup` from the top folder. It saves `backups/vendor-<date>-<time>.dump`, which git ignores, and prints its size. The file holds every account and password hash: keep it somewhere private, such as a personal cloud folder, never on GitHub. A failed backup leaves no file.

**To restore**, into an empty database (on the PC, `createdb -h localhost -U postgres vendor_restored`), load the file with `pg_restore --no-owner --no-privileges --exit-on-error -d <address> backups\vendor-<date>-<time>.dump`. It creates the `vendor_...` tables with every row. To put it back into the Gabox API's database, first drop its `vendor_...` tables, then load the file there the same way.

## The search schedule

cron-job.org starts the search on Render three times a day (`decisions/017-schedule.md`). The secret goes only into Render, the Gabox API on Vercel and cron-job.org, never into the repo or the chat.

1. On the PC, make a secret: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
2. In Render, under Environment, add `SEARCH_SECRET` with that value. Add the same value on Vercel, in the Gabox API project, as `VENDOR_SEARCH_SECRET`.
3. In cron-job.org, create one job:

| Field | Value |
|---|---|
| URL | the Render address followed by `/api/search/run` |
| Schedule | Custom: minutes `0` and `3`, hours `7`, `13` and `19`, every day, every month |
| Time zone | `America/Managua` |
| Advanced, request method | `POST` |
| Advanced, headers | `X-Search-Secret` with the secret |
| Notifications | Off for a failed run (the 0-minute call fails every time); on for the job being disabled |

To check it works, open Render's Logs. Each search writes `Search finished:` followed by each site and how many products it read. The calls at minute 0 show as failed in cron-job.org, because Render takes longer than its 30 seconds to wake up; the calls at minute 3 answer 202 with `{"started": true}`.
