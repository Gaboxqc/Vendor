# Vendor backend

FastAPI app. Needs Python 3.12 or newer. Everything runs on Gabriel's PC (`decisions/010-local-development.md`).

## Set up once

From this `backend` folder:

```
python -m venv .venv
.venv\Scripts\activate        (Windows)
source .venv/bin/activate     (Linux or Mac)
pip install -e ".[dev]"
```

The database is the PostgreSQL 17 installed on the PC (`winget install PostgreSQL.PostgreSQL.17`). Put its admin password in `.env` at the top folder, as in `.env.example`. The first `python run.py dev` creates the `vendor` user and the `vendor` and `vendor_test` databases, and writes their addresses into `.env`. Git ignores `.env`.

## Commands

| Does | Command | Run from |
|---|---|---|
| Updates the database, then starts the API and the screens | `python run.py dev` | the top folder |
| Creates a migration from changes in `app/models.py` | `python run.py migration "what changed"` | the top folder |
| Starts only the API at http://localhost:8000/api/health | `uvicorn app.main:app --reload` | `backend` |
| Everything CI runs | `python run.py check` | the top folder |
| Tests | `python run.py test` | the top folder |
| Linting | `ruff check .` | `backend` |
| Types (strict) | `mypy` | `backend` |

## The search schedule

cron-job.org starts the search on Render three times a day (`decisions/017-schedule.md`). The secret goes only into Render and cron-job.org, never into the repo or the chat.

1. On the PC, make a secret: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
2. In Render, under Environment, add `SEARCH_SECRET` with that value.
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
