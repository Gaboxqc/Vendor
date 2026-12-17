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
