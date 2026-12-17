"""The search job, against the test PostgreSQL and the saved pages. No test calls a real site."""

import os
from collections.abc import Callable, Iterator, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import NoReturn

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, func, select, text, update
from sqlalchemy.orm import Session

from app import db
from app.models import Deal, Match, Product, ShopItem, SourceRun
from app.search import LOCK_ID, Readers, run_search
from app.sources import dealnews
from app.sources.fetch import SourceError
from app.sources.shops import SIMAN, WALMART, parse_page
from app.sources.shops import ShopItem as ShopItemRead

BACKEND = Path(__file__).parent.parent
DATA = Path(__file__).parent / "data"
SIMAN_ITEMS = parse_page(SIMAN, (DATA / "siman_catalogue.json").read_text(encoding="utf-8"))
WALMART_ITEMS = parse_page(WALMART, (DATA / "walmart_catalogue.json").read_text(encoding="utf-8"))
# 11 real deals, of which 3 give a product key, plus two made to match a saved shop product.
FEED_DEALS = dealnews.parse_feed(
    (DATA / "dealnews_amazon_electronics.xml").read_text(encoding="utf-8")
)
S26 = dealnews.Deal(
    "Samsung Galaxy S26 Ultra 256GB Unlocked Smartphone for $899 + free shipping",
    Decimal("899.00"), Decimal("1299.99"), datetime(2026, 12, 16, 15, tzinfo=UTC), None,
    "https://www.dealnews.com/products/Samsung/Galaxy-S26-Ultra/1.html", None,
)
DUALSENSE = dealnews.Deal(
    "Sony PlayStation 5 DualSense Wireless Controller for $54 + free shipping",
    Decimal("54.00"), Decimal("74.99"), datetime(2026, 12, 16, 16, tzinfo=UTC), None,
    "https://www.dealnews.com/products/Sony/Play-Station-5-Dual-Sense/2.html", None,
)
DEALS = [*FEED_DEALS, S26, DUALSENSE]

ShopReader = Callable[[], Sequence[ShopItemRead]]

MORNING = datetime(2026, 12, 17, 12, tzinfo=UTC)
SIMAN_S26 = "Celular Samsung S26 Ultra"
WALMART_DUALSENSE = "Control PlayStation 5 Dualsense"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """The test database, built from the migrations."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        if os.environ.get("CI"):
            pytest.fail("TEST_DATABASE_URL is not set. CI must start a PostgreSQL.")
        pytest.skip("TEST_DATABASE_URL is not set. Run `python run.py dev` once to create it.")
    old = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = url
    try:
        config = Config(str(BACKEND / "alembic.ini"))
        command.upgrade(config, "head")
        engine = db.make_engine()
    finally:
        if old is None:
            del os.environ["DATABASE_URL"]
        else:
            os.environ["DATABASE_URL"] = old
    yield engine
    engine.dispose()


@pytest.fixture
def database(engine: Engine) -> Iterator[Engine]:
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE product, deal, shop_item, match, source_run RESTART IDENTITY CASCADE")
        )
    yield engine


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


def at(when: datetime) -> Callable[[], datetime]:
    return lambda: when


def shop_items(engine: Engine, shop: str) -> dict[str, tuple[Decimal, bool, datetime]]:
    with Session(engine) as session:
        return {
            i.title: (i.price_nio, i.in_stock, i.last_seen)
            for i in session.scalars(select(ShopItem).where(ShopItem.shop == shop))
        }


def runs(engine: Engine) -> list[tuple[str, bool, int, str]]:
    with Session(engine) as session:
        return [
            (r.site, r.ok, r.count, r.message)
            for r in session.scalars(select(SourceRun).order_by(SourceRun.id))
        ]


def matched_titles(engine: Engine) -> set[tuple[str, str]]:
    with Session(engine) as session:
        rows = session.execute(
            select(Product.name, ShopItem.title)
            .join(Match, Match.product_id == Product.id)
            .join(ShopItem, ShopItem.id == Match.shop_item_id)
            .where(Match.rejected.is_(False))
        )
        return {(name, title) for name, title in rows}


def test_a_search_saves_every_site_and_matches_by_key(database: Engine) -> None:
    result = run_search(database, readers(), at(MORNING))

    assert result.ran
    assert [(s.site, s.ok, s.count) for s in result.sites] == [
        ("Siman", True, 4), ("Walmart", True, 3), ("DealNews", True, 13),
    ]
    assert runs(database)[2] == ("DealNews", True, 13, "8 without a product key")
    assert len(shop_items(database, "Siman")) == 4
    assert all(in_stock for _, in_stock, _ in shop_items(database, "Walmart").values())
    with Session(database) as session:
        assert session.scalar(select(func.count()).select_from(Deal)) == 5
        s26 = session.scalars(select(Product).where(Product.brand == "samsung")).all()
        phone = next(p for p in s26 if "S26" in p.name)
        assert phone.name == "Samsung Galaxy S26 Ultra 256GB Unlocked Smartphone"
        assert phone.is_phone
        assert phone.weight_lb is None
    matches = matched_titles(database)
    assert len(matches) == 2
    assert {product for product, _ in matches} == {
        "Samsung Galaxy S26 Ultra 256GB Unlocked Smartphone",
        "Sony PlayStation 5 DualSense Wireless Controller",
    }
    shop_titles = sorted(title for _, title in matches)
    assert shop_titles[0].startswith(SIMAN_S26)
    assert shop_titles[1].startswith(WALMART_DUALSENSE)


def test_a_failing_site_keeps_its_old_prices(database: Engine) -> None:
    run_search(database, readers(), at(MORNING))
    siman_before = shop_items(database, "Siman")
    cheaper = [
        type(i)(i.shop, i.product_id, i.title, i.price_nio - 100, i.url) for i in WALMART_ITEMS
    ]

    result = run_search(
        database,
        readers(siman=fails("Siman"), walmart=lambda: cheaper),
        at(MORNING + timedelta(days=1)),
    )

    assert [(s.site, s.ok) for s in result.sites] == [
        ("Siman", False), ("Walmart", True), ("DealNews", True),
    ]
    assert runs(database)[3] == ("Siman", False, 0, "/api/catalog_system answered 503")
    # Siman: the same prices, still in stock, with the date they were really read.
    assert shop_items(database, "Siman") == siman_before
    assert all(seen == MORNING for _, _, seen in siman_before.values())
    # Walmart still updated.
    assert {price for price, _, _ in shop_items(database, "Walmart").values()} == {
        i.price_nio - 100 for i in WALMART_ITEMS
    }
    # Matches with Siman's saved items still count.
    assert len(matched_titles(database)) == 2


def test_any_error_in_a_site_is_a_failure_of_that_site_only(database: Engine) -> None:
    def broken() -> Sequence[ShopItemRead]:
        raise KeyError("productName")

    result = run_search(database, readers(walmart=broken), at(MORNING))

    assert [(s.site, s.ok, s.message) for s in result.sites] == [
        ("Siman", True, ""),
        ("Walmart", False, "KeyError('productName')"),
        ("DealNews", True, "8 without a product key"),
    ]
    assert shop_items(database, "Walmart") == {}


def test_zero_products_counts_as_a_failure(database: Engine) -> None:
    run_search(database, readers(), at(MORNING))
    walmart_before = shop_items(database, "Walmart")

    result = run_search(
        database, readers(walmart=lambda: [], deals=lambda: []), at(MORNING + timedelta(days=1))
    )

    assert [(s.site, s.ok, s.message) for s in result.sites] == [
        ("Siman", True, ""),
        ("Walmart", False, "answered with zero products"),
        ("DealNews", False, "answered with zero products"),
    ]
    # Nothing marked out of stock, nothing deleted.
    assert shop_items(database, "Walmart") == walmart_before
    with Session(database) as session:
        assert session.scalar(select(func.count()).select_from(Deal)) == 5


def test_a_product_gone_from_a_good_read_is_out_of_stock_not_deleted(database: Engine) -> None:
    run_search(database, readers(), at(MORNING))
    [gone, *rest] = WALMART_ITEMS

    result = run_search(database, readers(walmart=lambda: rest), at(MORNING + timedelta(days=1)))

    assert result.sites[1].message == "1 no longer in stock"
    walmart = shop_items(database, "Walmart")
    assert walmart[gone.title] == (gone.price_nio, False, MORNING)
    assert all(in_stock for title, (_, in_stock, _) in walmart.items() if title != gone.title)


def test_shops_are_read_once_a_day_and_deals_every_run(database: Engine) -> None:
    run_search(database, readers(), at(MORNING))

    def must_not_read() -> Sequence[ShopItemRead]:
        raise AssertionError("the shop was read again too soon")

    later = run_search(
        database,
        readers(siman=must_not_read, walmart=must_not_read),
        at(MORNING + timedelta(hours=6)),
    )
    next_day = run_search(database, readers(), at(MORNING + timedelta(hours=20)))

    assert [s.site for s in later.sites] == ["DealNews"]
    assert [s.site for s in next_day.sites] == ["Siman", "Walmart", "DealNews"]


def test_a_shop_that_failed_is_read_again_on_the_next_run(database: Engine) -> None:
    run_search(database, readers(siman=fails("Siman")), at(MORNING))

    result = run_search(database, readers(), at(MORNING + timedelta(hours=6)))

    assert [s.site for s in result.sites] == ["Siman", "DealNews"]
    assert len(shop_items(database, "Siman")) == 4


def test_two_searches_cannot_run_together(database: Engine) -> None:
    def must_not_read() -> NoReturn:
        raise AssertionError("a second search read a site")

    # Another search, on another connection, holds the lock.
    with database.connect() as other:
        assert other.execute(select(func.pg_try_advisory_lock(LOCK_ID))).scalar_one()

        result = run_search(
            database, readers(must_not_read, must_not_read, must_not_read), at(MORNING)
        )

        assert not result.ran
        assert runs(database) == []
        other.execute(select(func.pg_advisory_unlock(LOCK_ID)))
        other.commit()

    assert run_search(database, readers(), at(MORNING)).ran


def test_a_search_releases_the_lock_even_when_it_breaks(database: Engine) -> None:
    def broken_clock() -> datetime:
        raise RuntimeError("clock broke")

    with pytest.raises(RuntimeError):
        run_search(database, readers(), broken_clock)

    with database.connect() as other:
        assert other.execute(select(func.pg_try_advisory_lock(LOCK_ID))).scalar_one()
        other.execute(select(func.pg_advisory_unlock(LOCK_ID)))
        other.commit()


def test_a_rejected_match_stays_rejected(database: Engine) -> None:
    run_search(database, readers(), at(MORNING))
    with Session(database) as session:
        session.execute(update(Match).values(rejected=True))
        session.commit()

    run_search(database, readers(), at(MORNING + timedelta(days=1)))

    with Session(database) as session:
        assert [m.rejected for m in session.scalars(select(Match))] == [True, True]


def test_a_deal_read_again_is_updated_not_repeated(database: Engine) -> None:
    run_search(database, readers(), at(MORNING))
    cheaper = dealnews.Deal(
        S26.title, Decimal("849.00"), S26.usual_usd, S26.posted, None, S26.url, None
    )

    run_search(database, readers(deals=lambda: [cheaper]), at(MORNING + timedelta(hours=6)))

    with Session(database) as session:
        [deal] = session.scalars(select(Deal).where(Deal.url == S26.url)).all()
        assert deal.price_usd == Decimal("849.00")
        assert deal.last_seen == MORNING + timedelta(hours=6)
        assert session.scalar(select(func.count()).select_from(Product)) == 5
