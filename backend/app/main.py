"""Vendor's search engine on Render (decision 032): the trigger the scheduler calls, and a health
check. The screens are on Vercel and the data in the Gabox API, so nothing here serves sellers."""

import logging

from fastapi import FastAPI

from app.api import add_error_handlers, search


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
app = FastAPI(title="Vendor search engine")
add_error_handlers(app)
app.include_router(search.router, prefix="/api")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Answer if the engine is running. It has no database to check."""
    return {"status": "ok"}
