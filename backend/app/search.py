"""The search: read the sites and send what they say to the Gabox API (decision 032).

This service has no database. The Gabox API keeps every price and match, and decides what is due:

1. `POST /engine/start` answers with one run for each site to read now (shops about once a day,
   DealNews every time), or none when the last search began less than 2 hours ago.
2. Each site is read here, politely, then its result goes to `POST /engine/runs/{id}`, one site at
   a time. A site that fails, of any kind, is sent as a failure with the reason, and the API keeps
   its last good prices.

Every call carries the `X-Search-Secret` header. Buy or Skip is never worked out here.
"""

import logging
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.sources import dealnews, shops
from app.sources.fetch import PoliteReader, SourceError

log = logging.getLogger(__name__)

API_URL = "https://api.gabrielmayorga.dev/vendor/api"
# The API runs on Vercel, which may need a few seconds to start; saving a shop takes a few more.
API_TIMEOUT_SECONDS = 120.0


@dataclass(frozen=True)
class Readers:
    """Where each site's products come from. The real ones read the sites; tests read saved
    pages. Each reader returns everything the site has, or raises."""

    deals: Callable[[], Sequence[dealnews.Deal]]
    shops: dict[str, Callable[[], Sequence[shops.ShopItem]]]


def site_readers() -> Readers:
    """Readers for the real sites, each through its own `PoliteReader`."""

    def shop_reader(shop: shops.Shop) -> Callable[[], Sequence[shops.ShopItem]]:
        return lambda: shops.read_shop(PoliteReader(shop.name, shop.base_url), shop)

    return Readers(
        deals=lambda: dealnews.read_deals(PoliteReader(dealnews.SITE, dealnews.BASE_URL)),
        shops={shop.name: shop_reader(shop) for shop in shops.SHOPS},
    )


@dataclass(frozen=True)
class Run:
    id: int
    site: str


@dataclass(frozen=True)
class SiteResult:
    site: str
    ok: bool
    count: int
    message: str


@dataclass(frozen=True)
class SearchResult:
    """`ran` is False when the API said no search was due, and then nothing was read."""

    ran: bool
    sites: list[SiteResult] = field(default_factory=list)


def api_url() -> str:
    """The Gabox API's Vendor section. VENDOR_API_URL changes it, for a local API."""
    return os.environ.get("VENDOR_API_URL", "").rstrip("/") or API_URL


def secret() -> str:
    return os.environ.get("SEARCH_SECRET", "")


def api_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    return httpx.Client(
        base_url=api_url(),
        headers={"X-Search-Secret": secret()},
        timeout=API_TIMEOUT_SECONDS,
        transport=transport,
    )


def start(api: httpx.Client) -> list[Run] | None:
    """Ask the API which sites to read. None means no search is due."""
    response = api.post("/engine/start")
    response.raise_for_status()
    answer = response.json()
    if not answer["started"]:
        return None
    return [Run(id=run["id"], site=run["site"]) for run in answer["runs"]]


def read_and_send(api: httpx.Client, runs: Sequence[Run], readers: Readers) -> list[SiteResult]:
    """Read each site the API asked for and send its result. One site's failure, of any kind,
    never stops the others."""
    results = []
    for run in runs:
        body = _read(run.site, readers)
        response = api.post(f"/engine/runs/{run.id}", json=body)
        response.raise_for_status()
        answer = response.json()
        result = SiteResult(answer["site"], answer["ok"], answer["count"], answer["message"])
        if not result.ok:
            log.warning("%s failed, its saved prices are kept: %s", run.site, result.message)
        results.append(result)
    return results


def _read(site: str, readers: Readers) -> dict[str, Any]:
    try:
        if site == dealnews.SITE:
            return {"ok": True, "deals": [_deal(deal) for deal in readers.deals()]}
        read_shop = readers.shops.get(site)
        if read_shop is None:
            return {"ok": False, "message": f"this engine does not know {site}"}
        return {"ok": True, "shop_items": [_shop_item(item) for item in read_shop()]}
    except Exception as error:  # one site's failure, of any kind, must not stop the others
        message = error.message if isinstance(error, SourceError) else repr(error)
        return {"ok": False, "message": message}


def _deal(deal: dealnews.Deal) -> dict[str, Any]:
    return {
        "title": deal.title,
        "price_usd": str(deal.price_usd),
        "usual_usd": str(deal.usual_usd) if deal.usual_usd is not None else None,
        "posted": deal.posted.isoformat(),
        "ends": deal.ends.isoformat() if deal.ends else None,
        "url": deal.url,
        "image_url": deal.image_url,
    }


def _shop_item(item: shops.ShopItem) -> dict[str, Any]:
    return {
        "product_id": item.product_id,
        "title": item.title,
        "price_nio": str(item.price_nio),
        "url": item.url,
    }


def run_search(api: httpx.Client, readers: Readers | None = None) -> SearchResult:
    """One whole search: start it, then read and send every site that is due."""
    runs = start(api)
    if runs is None:
        return SearchResult(ran=False)
    return SearchResult(ran=True, sites=read_and_send(api, runs, readers or site_readers()))
