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

## Commands

| Does | Command | Run from |
|---|---|---|
| Starts the API at http://localhost:8000/api/health | `uvicorn app.main:app --reload` | `backend` |
| Everything CI runs | `python run.py check` | the top folder |
| Tests | `python run.py test` | the top folder |
| Linting | `ruff check .` | `backend` |
| Types (strict) | `mypy` | `backend` |
