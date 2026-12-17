"""The API, against the test PostgreSQL. The search reads saved pages, never the real sites."""

import logging
import secrets
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.accounts import create_account, set_money
from app.api import get_clock, get_engine, get_readers
from app.main import app
from app.models import Deal, Match, Product, ShopItem, SourceRun
from app.weights import estimate
from tests.test_search import readers

NOW = datetime(2026, 12, 17, 18, tzinfo=UTC)  # noon in Managua
SECRET = secrets.token_urlsafe(16)  # made fresh for each test run


@pytest.fixture
def client(database: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """A browser logged in as a seller. HTTPS, because the session cookie is Secure."""
    monkeypatch.setenv("SEARCH_SECRET", SECRET)
    app.dependency_overrides[get_engine] = lambda: database
    app.dependency_overrides[get_clock] = lambda: lambda: NOW
    app.dependency_overrides[get_readers] = readers
    password = secrets.token_urlsafe(12)
    # Enough money for every example; the money filter has its own tests below.
    set_money(database, create_account(database, "seller", password, NOW), Decimal("1000"))
    browser = TestClient(app, base_url="https://testserver")
    assert browser.post(
        "/api/login", json={"username": "seller", "password": password}
    ).status_code == 200
    yield browser
    app.dependency_overrides.clear()


def add_find(
    engine: Engine,
    name: str = "JBL Charge 6",
    amazon: str = "99.00",
    local: str | None = "6500.00",
    weight: str | None = "1.20",
    category: str | None = "speaker",
    is_phone: bool = False,
    posted: datetime = NOW - timedelta(days=1),
    ends: datetime | None = None,
    in_stock: bool = True,
    seen: datetime = NOW - timedelta(hours=1),
    rejected: bool = False,
) -> int:
    """One product with one Amazon deal and one matched shop price, or none if `local` is None.
    Returns the product id."""
    with Session(engine) as session:
        product = Product(
            key=f"{name.lower()}||||", name=name, brand=name.split()[0].lower(),
            category=category, is_phone=is_phone,
            weight_lb=Decimal(weight) if weight else None,
            weight_source="seller" if weight else None, created=NOW,
        )
        session.add(product)
        session.flush()
        session.add(Deal(
            product_id=product.id, title=f"{name} for ${amazon}", price_usd=Decimal(amazon),
            usual_usd=None, url=f"https://www.dealnews.com/{product.id}.html", image_url=None,
            posted=posted, ends=ends, last_seen=NOW - timedelta(hours=2),
        ))
        if local is None:
            session.commit()
            return product.id
        item = ShopItem(
            shop="Siman", shop_product_id=str(product.id), title=name,
            price_nio=Decimal(local), in_stock=in_stock,
            url=f"https://ni.siman.com/{product.id}/p", last_seen=seen,
        )
        session.add(item)
        session.flush()
        session.add(Match(product_id=product.id, shop_item_id=item.id, rejected=rejected))
        session.commit()
        return product.id


def finds(client: TestClient) -> list[dict[str, Any]]:
    response = client.get("/api/finds")
    assert response.status_code == 200
    items: list[dict[str, Any]] = response.json()["items"]
    return items


# POST /api/search/run


def source_runs(engine: Engine) -> int:
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(SourceRun)) or 0


@pytest.mark.parametrize("headers", [{}, {"X-Search-Secret": "wrong"}, {"X-Search-Secret": ""}])
def test_a_search_without_the_secret_is_refused(
    client: TestClient, database: Engine, headers: dict[str, str]
) -> None:
    response = client.post("/api/search/run", headers=headers)

    assert response.status_code == 401
    assert response.json()["code"] == "wrong_secret"
    assert source_runs(database) == 0


def test_no_secret_on_the_server_refuses_every_search(
    client: TestClient, database: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SEARCH_SECRET")

    response = client.post("/api/search/run", headers={"X-Search-Secret": SECRET})

    assert response.status_code == 401
    assert source_runs(database) == 0


def test_the_secret_starts_a_search(client: TestClient, database: Engine) -> None:
    response = client.post("/api/search/run", headers={"X-Search-Secret": SECRET})

    assert response.status_code == 202
    assert response.json() == {"started": True}
    # The test client waits for the background search, which read the saved pages.
    assert source_runs(database) == 3


def test_a_search_that_is_not_due_does_not_start(client: TestClient, database: Engine) -> None:
    with Session(database) as session:
        session.add(SourceRun(site="DealNews", started=NOW - timedelta(minutes=3), ok=True,
                              count=13, message=""))
        session.commit()

    response = client.post("/api/search/run", headers={"X-Search-Secret": SECRET})

    assert response.status_code == 202
    assert response.json() == {"started": False}
    assert source_runs(database) == 1


def test_one_day_of_the_schedule_runs_three_searches(
    client: TestClient, database: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    """cron-job.org calls at minute 0 and minute 3 of 7:00, 13:00 and 19:00 in Managua (decision
    017). Each pair starts one search, and each finished search says so in the log."""
    caplog.set_level(logging.INFO, logger="app")
    morning = datetime(2026, 12, 17, 13, tzinfo=UTC)  # 7:00 in Managua
    started = []
    for hours in (0, 6, 12):
        for minutes in (0, 3):
            when = morning + timedelta(hours=hours, minutes=minutes)
            app.dependency_overrides[get_clock] = lambda when=when: lambda: when
            response = client.post("/api/search/run", headers={"X-Search-Secret": SECRET})
            assert response.status_code == 202
            started.append(response.json()["started"])

    assert started == [True, False, True, False, True, False]
    finished = [r.getMessage() for r in caplog.records if "Search finished" in r.getMessage()]
    assert len(finished) == 3
    assert "DealNews ok, " in finished[0]


def test_the_app_messages_reach_the_server_log() -> None:
    """Render keeps what the app writes to standard error. Uvicorn only sets up its own loggers,
    so the app's info messages, such as a finished search, need a handler of their own."""
    logger = logging.getLogger("app.api.search")

    assert logger.isEnabledFor(logging.INFO)
    assert logging.getLogger("app").handlers


# GET /api/finds


def test_finds_gives_the_first_example(client: TestClient, database: Engine) -> None:
    product_id = add_find(database)

    [item] = finds(client)

    assert item == {
        "product_id": product_id, "name": "JBL Charge 6", "amazon_usd": "99.00",
        "shipping_usd": "8.40", "weight_lb": "1.20", "weight_source": "seller",
        "max_usd": "119.82", "sell_nio": "5980.00", "profit_usd": "52.88",
        "deal_url": f"https://www.dealnews.com/{product_id}.html",
        "deal_seen_at": "2026-12-17T16:00:00Z",
        "prices": [{
            "source": "Siman", "price_nio": "6500.00", "seen_on": "2026-12-17",
            "url": f"https://ni.siman.com/{product_id}/p", "shop_item_id": 1,
            "typed_price_id": None, "mine": False,
        }],
    }


def test_a_phone_pays_the_flat_fee(client: TestClient, database: Engine) -> None:
    add_find(database, "Samsung Galaxy A57", amazon="200.00", local="12000.00", weight=None,
             category="phone", is_phone=True)

    [item] = finds(client)

    assert (item["max_usd"], item["shipping_usd"], item["weight_lb"]) == ("203.75", "35.00", None)


def test_a_product_without_weight_uses_the_estimate_for_its_kind(
    client: TestClient, database: Engine
) -> None:
    add_find(database, weight=None, category="earbuds")

    [item] = finds(client)

    assert estimate("earbuds") == Decimal("0.50")
    assert (item["weight_lb"], item["weight_source"], item["shipping_usd"]) == (
        "0.50", "estimate", "3.50",
    )


@pytest.mark.parametrize(
    "left_out",
    [
        {"amazon": "130.00"},  # Skip
        {"rejected": True},
        {"in_stock": False},
        {"ends": NOW - timedelta(minutes=1)},
        {"posted": NOW - timedelta(days=7, minutes=1)},
        {"seen": NOW - timedelta(days=31)},
        {"weight": None, "category": None},  # no weight, no kind to guess from
        {"weight": None, "category": "tv"},  # too varied to guess
    ],
)
def test_finds_leaves_out_what_is_not_a_buy(
    client: TestClient, database: Engine, left_out: dict[str, Any]
) -> None:
    add_find(database, **left_out)

    assert finds(client) == []


def test_finds_is_ordered_by_profit_and_uses_the_cheapest_deal(
    client: TestClient, database: Engine
) -> None:
    small = add_find(database, "Anker Soundcore", amazon="40.00", local="3000.00")
    big = add_find(database)
    with Session(database) as session:
        session.add(Deal(
            product_id=small, title="Anker Soundcore cheaper", price_usd=Decimal("20.00"),
            usual_usd=None, url="https://www.dealnews.com/cheaper.html", image_url=None,
            posted=NOW - timedelta(days=1), ends=None, last_seen=NOW,
        ))
        session.commit()

    items = finds(client)

    assert [i["product_id"] for i in items] == [big, small]
    assert items[1]["amazon_usd"] == "20.00"


def change_money(client: TestClient, money: str) -> None:
    response = client.patch("/api/me", json={"money_usd": money})
    assert response.status_code == 200
    assert response.json()["money_usd"] == money


def test_lowering_the_money_to_50_removes_everything_that_costs_more(
    client: TestClient, database: Engine
) -> None:
    cheap = add_find(database, "Anker Soundcore", amazon="40.00", local="3000.00")  # $48.40
    exact = add_find(database, "Anker Life", amazon="41.60", local="3000.00")  # $50.00
    add_find(database, "Anker Space", amazon="41.61", local="3000.00")  # $50.01
    add_find(database)  # $99 plus $8.40 of shipping
    assert len(finds(client)) == 4

    change_money(client, "50.00")

    assert sorted(i["product_id"] for i in finds(client)) == [cheap, exact]


def test_the_money_counts_shipping(client: TestClient, database: Engine) -> None:
    add_find(database)  # $99 plus $8.40 of shipping

    change_money(client, "100.00")
    assert finds(client) == []

    change_money(client, "107.40")
    assert len(finds(client)) == 1


def test_one_sellers_money_does_not_change_anothers_list(
    client: TestClient, database: Engine
) -> None:
    add_find(database)
    password = secrets.token_urlsafe(12)
    set_money(database, create_account(database, "other", password, NOW), Decimal("1000"))
    other = TestClient(app, base_url="https://testserver")
    other.post("/api/login", json={"username": "other", "password": password})

    change_money(client, "50.00")

    assert finds(client) == []
    assert len(finds(other)) == 1


# GET /api/sources


def test_sources_names_a_failed_site_and_its_last_good_read(
    client: TestClient, database: Engine
) -> None:
    good = NOW - timedelta(days=1)
    with Session(database) as session:
        session.add_all([
            SourceRun(site="Siman", started=good, ended=good, ok=True, count=4, message=""),
            SourceRun(site="Siman", started=NOW, ended=NOW, ok=False, count=0,
                      message="/api/catalog_system answered 503"),
        ])
        session.commit()

    response = client.get("/api/sources")

    assert response.status_code == 200
    sites = {s["site"]: s for s in response.json()["sites"]}
    assert list(sites) == ["DealNews", "Siman", "Walmart"]
    assert sites["Siman"]["last_run"]["ok"] is False
    assert sites["Siman"]["last_run"]["message"] == "/api/catalog_system answered 503"
    assert sites["Siman"]["last_good_read"] == "2026-12-16T18:00:00Z"
    assert sites["DealNews"] == {"site": "DealNews", "last_run": None, "last_good_read": None}


def test_errors_have_a_code_and_a_message(client: TestClient) -> None:
    response = client.get("/api/nothing-here")

    assert response.status_code == 404
    assert response.json() == {"code": "not_found", "message": "Not Found"}
