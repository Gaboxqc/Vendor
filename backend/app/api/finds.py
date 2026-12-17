"""`GET /api/finds`: products worth buying now, most profit first. Buy or Skip is worked out here on
each request with `rule.py`, never saved."""

from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import Engine, or_, select
from sqlalchemy.orm import Session

from app import rule, settings, weights
from app.accounts import SignedIn
from app.api import MANAGUA, get_clock, get_engine
from app.api.login import current_account
from app.models import Deal, Match, Product, ShopItem

router = APIRouter()

# A deal disappears when its end date passes, or 7 days after it was posted.
DEAL_LIFE = timedelta(days=7)


class Price(BaseModel):
    source: str
    price_nio: str
    seen_on: date
    url: str
    shop_item_id: int


class Find(BaseModel):
    product_id: int
    name: str
    amazon_usd: str
    shipping_usd: str
    weight_lb: str | None
    weight_source: str | None
    max_usd: str
    sell_nio: str
    profit_usd: str
    deal_url: str
    deal_seen_at: datetime
    prices: list[Price]


class Finds(BaseModel):
    items: list[Find]


def money(amount: Decimal) -> str:
    return f"{amount:.2f}"


def managua_date(when: datetime) -> date:
    return when.astimezone(MANAGUA).date()


def weight_of(product: Product) -> tuple[Decimal | None, str | None]:
    """The weight to ship by: the saved one, else an estimate for its kind, else none."""
    if product.weight_lb is not None:
        return product.weight_lb, product.weight_source
    guess = weights.estimate(product.category)
    return (guess, weights.ESTIMATE) if guess is not None else (None, None)


def find_products(session: Session, now: datetime, money_usd: Decimal) -> list[Find]:
    """What is worth buying now with `money_usd` to spend: Amazon price plus shipping at most
    that. The rule uses the shared settings as they are now."""
    shared = settings.load(session)
    today = managua_date(now)
    deals: dict[int, Deal] = {}
    for deal in session.scalars(
        select(Deal).where(
            or_(Deal.ends.is_(None), Deal.ends > now), Deal.posted >= now - DEAL_LIFE
        )
    ):
        best = deals.get(deal.product_id)
        if best is None or deal.price_usd < best.price_usd:
            deals[deal.product_id] = deal
    if not deals:
        return []

    prices: dict[int, list[Price]] = {}
    for product_id, item in session.execute(
        select(Match.product_id, ShopItem)
        .join(ShopItem, ShopItem.id == Match.shop_item_id)
        .where(Match.product_id.in_(deals), Match.rejected.is_(False), ShopItem.in_stock)
        .order_by(ShopItem.price_nio, ShopItem.id)
    ):
        seen_on = managua_date(item.last_seen)
        if rule.counts(rule.LocalPrice(item.price_nio, seen_on), today):
            prices.setdefault(product_id, []).append(
                Price(source=item.shop, price_nio=money(item.price_nio), seen_on=seen_on,
                      url=item.url, shop_item_id=item.id)
            )

    finds = []
    for product in session.scalars(select(Product).where(Product.id.in_(prices))):
        weight, source = weight_of(product)
        if weight is None and not product.is_phone:
            continue  # shipping cannot be known until someone gives a weight
        deal = deals[product.id]
        local = [rule.LocalPrice(Decimal(p.price_nio), p.seen_on) for p in prices[product.id]]
        answer = rule.decide(
            deal.price_usd, weight or Decimal(0), product.is_phone, local, today, shared
        )
        if (
            answer.verdict is not rule.Verdict.BUY
            or answer.max_usd is None
            or answer.sell_nio is None
            or answer.profit_usd is None
        ):
            continue
        if deal.price_usd + answer.shipping_usd > money_usd:
            continue  # more than the seller has to spend
        finds.append(
            Find(
                product_id=product.id, name=product.name, amazon_usd=money(deal.price_usd),
                shipping_usd=money(answer.shipping_usd),
                weight_lb=money(weight) if weight is not None else None, weight_source=source,
                max_usd=money(answer.max_usd), sell_nio=money(answer.sell_nio),
                profit_usd=money(answer.profit_usd), deal_url=deal.url,
                deal_seen_at=deal.last_seen.astimezone(UTC), prices=prices[product.id],
            )
        )
    finds.sort(key=lambda f: (-Decimal(f.profit_usd), f.product_id))
    return finds


@router.get("/finds")
def get_finds(
    engine: Annotated[Engine, Depends(get_engine)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    account: Annotated[SignedIn, Depends(current_account)],
) -> Finds:
    """Products to buy, with prices, maximum and profit, that the seller has the money for."""
    with Session(engine) as session:
        return Finds(items=find_products(session, clock(), account.money_usd))
