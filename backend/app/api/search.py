"""`POST /api/search/run`: the scheduler starts a search here, with the secret header.

The Gabox API decides whether a search is due and which sites to read, so this answers at once
with what it said. The sites are then read in the background, which takes minutes."""

import hmac
import logging
from typing import Annotated

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, Header
from pydantic import BaseModel

from app.api import ApiError, get_api, get_readers
from app.search import Readers, Run, SearchResult, read_and_send, secret, site_readers, start

log = logging.getLogger(__name__)
router = APIRouter()


class SearchStarted(BaseModel):
    started: bool


def secret_is_right(given: str | None) -> bool:
    """True only if the server has a secret and the header carries exactly that one."""
    expected = secret()
    if not expected or not given:
        return False
    return hmac.compare_digest(given.encode(), expected.encode())


def _search_in_background(api: httpx.Client, runs: list[Run], readers: Readers | None) -> None:
    try:
        sites = read_and_send(api, runs, readers or site_readers())
    except Exception:
        log.exception("The search broke. Sites not sent yet keep their saved prices.")
        return
    finally:
        api.close()
    log.info("Search finished: %s", describe(SearchResult(ran=True, sites=sites)))


def describe(result: SearchResult) -> str:
    """One line for the log, such as "DealNews ok, 84; Siman failed (timed out)"."""
    if not result.ran:
        return "no search was due, so nothing was read"
    return "; ".join(
        f"{site.site} ok, {site.count}" if site.ok else f"{site.site} failed ({site.message})"
        for site in result.sites
    )


@router.post("/search/run", status_code=202)
def start_search(
    background: BackgroundTasks,
    api: Annotated[httpx.Client, Depends(get_api)],
    readers: Annotated[Readers | None, Depends(get_readers)],
    x_search_secret: Annotated[str | None, Header()] = None,
) -> SearchStarted:
    """Start a search if the Gabox API says one is due, and answer at once."""
    if not secret_is_right(x_search_secret):
        raise ApiError(401, "wrong_secret", "The search secret is missing or wrong.")
    try:
        runs = start(api)
    except httpx.HTTPError as failed:
        api.close()
        log.warning("The Gabox API did not start a search: %r", failed)
        raise ApiError(502, "api_unreachable", "The Gabox API did not answer.") from failed
    if runs is None:
        api.close()
        return SearchStarted(started=False)
    background.add_task(_search_in_background, api, runs, readers)
    return SearchStarted(started=True)
