"""The Vendor web app: the API under /api, and the built React screens everywhere else."""

import logging
import os
from collections.abc import Awaitable, Callable
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Request, Response
from fastapi.staticfiles import StaticFiles

from app import db
from app.api import (
    add_error_handlers,
    admin,
    error,
    finds,
    login,
    prices,
    products,
    public_url,
    purchases,
    search,
    sources,
)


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
# Open to anyone: logging in, and the search trigger, which checks its own secret.
app.include_router(login.public, prefix="/api")
app.include_router(search.router, prefix="/api")
# Everything else answers 401 without a live session. New routers go here.
for router in (
    login.private, finds.router, prices.router, products.router, purchases.router,
    sources.router, admin.router,
):
    app.include_router(router, prefix="/api", dependencies=[Depends(login.current_account)])

CHANGES = {"POST", "PUT", "PATCH", "DELETE"}

# The personal site leaves its own headers off /vendor, so Vendor sends these itself.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}


def origin_is_ours(origin: str, host: str | None) -> bool:
    """True if the page that sent the request came from this server's own address, or from the
    address sellers use when the personal site forwards to this server (PUBLIC_URL)."""
    sender = urlsplit(origin)
    if host is not None and sender.netloc == host:
        return True
    url = public_url()
    if url is None:
        return False
    public = urlsplit(url)
    return (sender.scheme, sender.netloc) == (public.scheme, public.netloc)


@app.middleware("http")
async def refuse_other_sites(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Refuse a change sent by a page on another site. Browsers always send Origin with a change
    from a page; the scheduler sends none, and its secret protects it."""
    origin = request.headers.get("origin")
    if (
        request.method in CHANGES
        and origin is not None
        and not origin_is_ours(origin, request.headers.get("host"))
    ):
        refused = error(403, "wrong_origin", "Changes are only accepted from Vendor's own pages.")
        refused.headers.update(SECURITY_HEADERS)
        return refused
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    return response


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
