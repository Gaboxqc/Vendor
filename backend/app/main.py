"""The Vendor web app: the API under /api, and the built React screens everywhere else."""

import logging
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import db
from app.api import add_error_handlers, finds, search, sources


def show_app_messages() -> None:
    """Send the app's own messages, from info up, to standard error, which Render keeps as the log.
    Uvicorn sets up only its own loggers, so without this a finished search leaves no trace."""
    logger = logging.getLogger("app")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s: %(name)s: %(message)s"))
        logger.addHandler(handler)


show_app_messages()
app = FastAPI(title="Vendor")
add_error_handlers(app)
for module in (search, finds, sources):
    app.include_router(module.router, prefix="/api")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Answer if the API is running, and whether the database answers."""
    return {"status": "ok", "database": "ok" if db.database_answers() else "down"}


def screens_folder() -> Path:
    """The built React app. The Docker image sets FRONTEND_DIST; on the PC it is frontend/dist."""
    default = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    return Path(os.environ.get("FRONTEND_DIST", default))


# Last, so /api routes win. On the PC, `npm run dev` serves the screens instead.
if screens_folder().is_dir():
    app.mount("/", StaticFiles(directory=screens_folder(), html=True), name="screens")
