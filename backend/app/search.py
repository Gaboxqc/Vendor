"""The search job: read the sites, save what they say, and match deals with shop products.

One run, under a PostgreSQL lock so two searches never run together:

1. Read Siman and Walmart, if their last good read is old enough (about once a day).
2. Read DealNews, every run.
3. Save each site in its own transaction, with a `source_run` row saying what happened.
4. Match products and shop items that have the same key.

A site that fails, or answers with zero products, is recorded as failed and its saved rows are
left exactly as they were: old prices keep their dates. The other sites still update. Buy or Skip
is never saved here; it depends on the seller and is worked out on each request. See decision 014.
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import Connection, Engine, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import db
from app.matching import OFFER, ProductKey, product_key, same_product
from app.models import Deal, Match, Product, ShopItem, SourceRun
from app.sources import dealnews, shops
from app.sources.fetch import PoliteReader, SourceError

log = logging.getLogger(__name__)

# Any fixed number works, as long as nothing else in the database uses it as a lock.
LOCK_ID = 2026_12_11
# Shop prices are read once a day. A little under 24 hours, so a run that starts a few minutes
# earlier than yesterday's still reads them.
SHOPS_EVERY = timedelta(hours=20)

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
class SiteResult:
    site: str
    ok: bool
    count: int
    message: str


@dataclass(frozen=True)
class SearchResult:
    """`ran` is False when another search held the lock, and then nothing was read."""

    ran: bool
    sites: list[SiteResult] = field(default_factory=list)


def run_search(
    engine: Engine | None = None,
    readers: Readers | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> SearchResult:
    """Run one search, unless another one is running."""
    readers = readers or site_readers()
    with (engine or db.engine()).connect() as connection:
        if not connection.execute(select(func.pg_try_advisory_lock(LOCK_ID))).scalar_one():
            connection.rollback()
            log.info("Another search is running, so this one did not start.")
            return SearchResult(ran=False)
        connection.commit()
        try:
            with Session(connection) as session:
                return SearchResult(ran=True, sites=_search(session, readers, clock))
        finally:
            _unlock(connection)


def _unlock(connection: Connection) -> None:
    """Release the lock. If that fails, close the connection, which releases it too, so a broken
    run can never leave the lock held by a connection waiting in the pool."""
    try:
        connection.rollback()
        connection.execute(select(func.pg_advisory_unlock(LOCK_ID)))
        connection.commit()
    except Exception:
        connection.invalidate()
        raise


def _search(session: Session, readers: Readers, clock: Callable[[], datetime]) -> list[SiteResult]:
    results = []
    for site, read_shop in readers.shops.items():
        if _shop_is_due(session, site, clock()):
            results.append(_site(session, site, read_shop, _save_shop_items, clock))
    results.append(_site(session, dealnews.SITE, readers.deals, _save_deals, clock))
    _match(session)
    session.commit()
    return results


def _shop_is_due(session: Session, site: str, now: datetime) -> bool:
    last_good = session.scalar(
        select(func.max(SourceRun.started)).where(SourceRun.site == site, SourceRun.ok)
    )
    return last_good is None or now - last_good >= SHOPS_EVERY


def _site[T](
    session: Session,
    site: str,
    read: Callable[[], Sequence[T]],
    save: Callable[[Session, str, Sequence[T], datetime], str],
    clock: Callable[[], datetime],
) -> SiteResult:
    """Read one site and save what it gave, in one transaction. A failure saves nothing but the
    `source_run` row that says so."""
    run = SourceRun(site=site, started=clock(), ok=False, count=0, message="")
    session.add(run)
    session.commit()  # the run shows as started, even if what follows stops halfway
    try:
        found = read()
        if not found:
            raise SourceError(site, "answered with zero products")
    except Exception as error:  # one site's failure, of any kind, must not stop the others
        message = error.message if isinstance(error, SourceError) else repr(error)
        log.warning("%s failed, its saved prices are kept: %s", site, message)
        run.ended, run.message = clock(), message
        session.commit()
        return SiteResult(site, ok=False, count=0, message=message)
    run.message = save(session, site, found, run.started)
    run.ended, run.ok, run.count = clock(), True, len(found)
    session.commit()
    return SiteResult(site, ok=True, count=len(found), message=run.message)


def _save_shop_items(
    session: Session, site: str, items: Sequence[shops.ShopItem], seen: datetime
) -> str:
    """Save every item read, and mark the shop's other items out of stock. Nothing is deleted."""
    for item in items:
        statement = insert(ShopItem).values(
            shop=site, shop_product_id=item.product_id, title=item.title,
            price_nio=item.price_nio, in_stock=True, url=item.url, last_seen=seen,
        )
        session.execute(
            statement.on_conflict_do_update(
                constraint="uq_shop_item",
                set_={
                    "price_nio": statement.excluded.price_nio,
                    "in_stock": True,
                    "url": statement.excluded.url,
                    "last_seen": seen,
                },
            )
        )
    gone = session.execute(
        update(ShopItem)
        .where(ShopItem.shop == site, ShopItem.in_stock, ShopItem.last_seen < seen)
        .values(in_stock=False)
        .returning(ShopItem.id)
    ).all()
    return f"{len(gone)} no longer in stock" if gone else ""


def _save_deals(session: Session, site: str, deals: Sequence[dealnews.Deal], seen: datetime) -> str:
    """Save every deal whose title gives a product key, under the product with that key."""
    without_key = 0
    for deal in deals:
        key = product_key(deal.title)
        if key is None:
            without_key += 1  # it could never match anything, and nobody can price it
            continue
        values = {
            "product_id": _product_id(session, key, deal.title, seen),
            "title": deal.title, "price_usd": deal.price_usd, "usual_usd": deal.usual_usd,
            "image_url": deal.image_url, "posted": deal.posted, "ends": deal.ends,
            "last_seen": seen,
        }
        statement = insert(Deal).values(url=deal.url, **values)
        session.execute(statement.on_conflict_do_update(index_elements=["url"], set_=values))
    return f"{without_key} without a product key" if without_key else ""


def _product_id(session: Session, key: ProductKey, title: str, now: datetime) -> int:
    """The product with this key, created from this deal's title if it is new."""
    session.execute(
        insert(Product)
        .values(
            key=key.text, name=OFFER.sub("", title).strip() or title, brand=key.brand,
            category=key.kind, is_phone=key.is_phone, created=now,
        )
        .on_conflict_do_nothing(index_elements=["key"])
    )
    return session.execute(select(Product.id).where(Product.key == key.text)).scalar_one()


def _stored_key(product: Product) -> ProductKey:
    brand, model, version, storage, size = product.key.split("|")
    return ProductKey(brand, model, version, storage or None, size or None, product.category)


def _match(session: Session) -> None:
    """Add a match for each product and shop item with the same key, and drop matches that no
    longer hold. A rejected match is never touched, so it never comes back."""
    items_by_key: dict[str, list[tuple[int, ProductKey]]] = {}
    for item_id, title in session.execute(select(ShopItem.id, ShopItem.title)):
        key = product_key(title)
        if key is not None:
            items_by_key.setdefault(key.text, []).append((item_id, key))
    wanted = set()
    for product in session.scalars(select(Product)):
        product_key_ = _stored_key(product)
        for item_id, item_key in items_by_key.get(product.key, []):
            if same_product(product_key_, item_key):
                wanted.add((product.id, item_id))

    existing = {
        (m.product_id, m.shop_item_id): m.rejected for m in session.scalars(select(Match))
    }
    for product_id, item_id in wanted - existing.keys():
        session.add(Match(product_id=product_id, shop_item_id=item_id, rejected=False))
    for product_id, item_id in existing.keys() - wanted:
        if not existing[(product_id, item_id)]:
            session.execute(
                delete(Match).where(Match.product_id == product_id, Match.shop_item_id == item_id)
            )
