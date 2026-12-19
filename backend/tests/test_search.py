"""The search reads the sites and sends each one's result to the Gabox API. The reads are saved
real pages; the API is the fake in conftest.py."""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from app.search import Readers, run_search
from app.sources import dealnews
from app.sources.fetch import SourceError
from app.sources.shops import SIMAN, WALMART, parse_page
from app.sources.shops import ShopItem as ShopItemRead
from tests.conftest import SECRET, FakeApi

DATA = Path(__file__).parent / "data"
SIMAN_ITEMS = parse_page(SIMAN, (DATA / "siman_catalogue.json").read_text(encoding="utf-8"))
WALMART_ITEMS = parse_page(WALMART, (DATA / "walmart_catalogue.json").read_text(encoding="utf-8"))
FEED_DEALS = dealnews.parse_feed(
    (DATA / "dealnews_amazon_electronics.xml").read_text(encoding="utf-8")
)
S26 = dealnews.Deal(
    "Samsung Galaxy S26 Ultra 256GB Unlocked Smartphone for $899 + free shipping",
    Decimal("899.00"), Decimal("1299.99"), datetime(2026, 12, 16, 15, tzinfo=UTC), None,
    "https://www.dealnews.com/products/Samsung/Galaxy-S26-Ultra/1.html", None,
)
DEALS = [*FEED_DEALS, S26]

ShopReader = Callable[[], Sequence[ShopItemRead]]


def readers(
    siman: ShopReader = lambda: SIMAN_ITEMS,
    walmart: ShopReader = lambda: WALMART_ITEMS,
    deals: Callable[[], Sequence[dealnews.Deal]] = lambda: DEALS,
) -> Readers:
    return Readers(deals=deals, shops={"Siman": siman, "Walmart": walmart})


def fails(site: str) -> ShopReader:
    def read() -> Sequence[ShopItemRead]:
        raise SourceError(site, "/api/catalog_system answered 503")

    return read


def test_a_search_sends_every_site_the_api_asks_for(fake_api: FakeApi) -> None:
    result = run_search(fake_api.client(), readers())

    assert result.ran
    assert [(s.site, s.ok, s.count) for s in result.sites] == [
        ("Siman", True, 4), ("Walmart", True, 3), ("DealNews", True, 12),
    ]
    assert fake_api.secrets_seen == [SECRET] * 4
    first = fake_api.sent[1]["shop_items"][0]
    assert first == {
        "product_id": SIMAN_ITEMS[0].product_id, "title": SIMAN_ITEMS[0].title,
        "price_nio": str(SIMAN_ITEMS[0].price_nio), "url": SIMAN_ITEMS[0].url,
    }
    s26 = fake_api.sent[3]["deals"][-1]
    assert s26 == {
        "title": S26.title, "price_usd": "899.00", "usual_usd": "1299.99",
        "posted": "2026-12-16T15:00:00+00:00", "ends": None, "url": S26.url, "image_url": None,
    }


def test_only_the_sites_the_api_asks_for_are_read(fake_api: FakeApi) -> None:
    fake_api.runs = [{"id": 7, "site": "DealNews"}]

    def must_not_read() -> Sequence[ShopItemRead]:
        raise AssertionError("a shop was read although the API did not ask for it")

    result = run_search(fake_api.client(), readers(must_not_read, must_not_read))

    assert [s.site for s in result.sites] == ["DealNews"]


def test_no_search_due_reads_nothing(fake_api: FakeApi) -> None:
    fake_api.runs = None

    def must_not_read() -> Sequence[ShopItemRead]:
        raise AssertionError("a site was read although no search was due")

    result = run_search(fake_api.client(), readers(must_not_read, must_not_read))

    assert not result.ran
    assert fake_api.sent == {}


def test_a_failing_site_keeps_its_old_prices(fake_api: FakeApi) -> None:
    """The site is sent as failed, with its reason, and nothing it read; the API then keeps its
    saved prices (tested in gabox-api's test_vendor_search.py)."""
    result = run_search(fake_api.client(), readers(siman=fails("Siman")))

    assert fake_api.sent[1] == {"ok": False, "message": "/api/catalog_system answered 503"}
    assert [(s.site, s.ok) for s in result.sites] == [
        ("Siman", False), ("Walmart", True), ("DealNews", True),
    ]


def test_any_error_in_a_site_is_a_failure_of_that_site_only(fake_api: FakeApi) -> None:
    def broken() -> Sequence[ShopItemRead]:
        raise KeyError("productName")

    result = run_search(fake_api.client(), readers(walmart=broken))

    assert fake_api.sent[2] == {"ok": False, "message": "KeyError('productName')"}
    assert [(s.site, s.ok) for s in result.sites] == [
        ("Siman", True), ("Walmart", False), ("DealNews", True),
    ]


def test_zero_products_is_sent_and_the_api_calls_it_a_failure(fake_api: FakeApi) -> None:
    result = run_search(fake_api.client(), readers(walmart=lambda: []))

    assert fake_api.sent[2] == {"ok": True, "shop_items": []}
    assert result.sites[1].message == "answered with zero products"


def test_an_api_that_fails_stops_the_search_loudly(fake_api: FakeApi) -> None:
    fake_api.fail_with = 500

    with pytest.raises(httpx.HTTPStatusError):
        run_search(fake_api.client(), readers())
