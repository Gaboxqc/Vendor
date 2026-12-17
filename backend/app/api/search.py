"""`POST /api/search/run`: the scheduler starts a search here, with the secret header."""

import hmac
import logging
import os
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header
from pydantic import BaseModel
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.api import ApiError, get_clock, get_engine, get_readers
from app.models import SourceRun
from app.search import Readers, SearchResult, run_search

log = logging.getLogger(__name__)
router = APIRouter()

# The scheduler calls twice, 3 minutes apart, the first call only to wake the server. Searches run
# 3 times a day, so anything under a few hours keeps the second call from starting another one.
SEARCH_EVERY = timedelta(hours=2)


class SearchStarted(BaseModel):
    started: bool


def secret_is_right(given: str | None) -> bool:
    """True only if the server has a secret and the header carries exactly that one."""
    expected = os.environ.get("SEARCH_SECRET", "")
    if not expected or not given:
        return False
    return hmac.compare_digest(given.encode(), expected.encode())


def search_is_due(engine: Engine, now: datetime) -> bool:
    with Session(engine) as session:
        last = session.scalar(select(func.max(SourceRun.started)))
    return last is None or now - last >= SEARCH_EVERY


def _search_in_background(
    engine: Engine, readers: Readers | None, clock: Callable[[], datetime]
) -> None:
    try:
        result = run_search(engine, readers, clock)
    except Exception:
        log.exception("The search broke.")
        return
    log.info("Search finished: %s", describe(result))


def describe(result: SearchResult) -> str:
    """One line for the log, such as "DealNews ok, 84; Siman failed (timed out)"."""
    if not result.ran:
        return "another search was running, so this one read nothing"
    return "; ".join(
        f"{site.site} ok, {site.count}" if site.ok else f"{site.site} failed ({site.message})"
        for site in result.sites
    )


@router.post("/search/run", status_code=202)
def start_search(
    background: BackgroundTasks,
    engine: Annotated[Engine, Depends(get_engine)],
    readers: Annotated[Readers | None, Depends(get_readers)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    x_search_secret: Annotated[str | None, Header()] = None,
) -> SearchStarted:
    """Start a search if one is due, and answer at once. Two searches never run together: the
    search job holds a database lock."""
    if not secret_is_right(x_search_secret):
        raise ApiError(401, "wrong_secret", "The search secret is missing or wrong.")
    if not search_is_due(engine, clock()):
        return SearchStarted(started=False)
    background.add_task(_search_in_background, engine, readers, clock)
    return SearchStarted(started=True)
