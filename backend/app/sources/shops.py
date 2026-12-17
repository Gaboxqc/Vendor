"""Reads the prices of products in stock at Siman and Walmart Nicaragua.

Both shops run the same catalogue system, which answers a search with a list of products, each
with its versions and, for each version, the sellers' prices and units in stock. A version counts
only if it has units, says it is available and has a real price. See decision 013.
"""

import json
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from urllib.parse import urlsplit

from app.sources.fetch import PoliteReader, SourceError

PAGE_SIZE = 50  # the most the catalogue answers with at once
MAX_PAGES = 20  # per section; far more than any section has, so reaching it means something broke
SEARCH = "/api/catalog_system/pub/products/search/?fq=C:/{section}/&_from={start}&_to={end}"
# The shops write C$10,000,000 on versions they have not priced. No tech product costs this much.
NO_PRICE_FROM = Decimal(1_000_000)
# "128GB", "1 TB": a version's name says its storage when the product's name does not.
STORAGE = re.compile(r"\b(\d+)\s?(GB|TB)\b", re.I)


@dataclass(frozen=True)
class Shop:
    name: str
    base_url: str
    sections: tuple[str, ...]  # phones, computers, audio, watches or games


SIMAN = Shop("Siman", "https://ni.siman.com", ("35/92", "35/93", "35/94", "35/95"))
WALMART = Shop("Walmart", "https://www.walmart.com.ni", ("13/106", "13/107", "13/109", "13/110"))
SHOPS = (SIMAN, WALMART)


@dataclass(frozen=True)
class ShopItem:
    shop: str
    product_id: str
    title: str
    price_nio: Decimal
    url: str


def read_shop(reader: PoliteReader, shop: Shop) -> list[ShopItem]:
    """Every product in stock in the shop's sections, without repeats. Zero is a failure."""
    items: dict[tuple[str, str], ShopItem] = {}
    for section in shop.sections:
        for item in _read_section(reader, shop, section):
            items.setdefault((item.product_id, item.title), item)
    if not items:
        raise SourceError(shop.name, "the catalogue had no products in stock")
    return list(items.values())


def _read_section(reader: PoliteReader, shop: Shop, section: str) -> list[ShopItem]:
    items = []
    for page in range(MAX_PAGES):
        start = page * PAGE_SIZE
        path = SEARCH.format(section=section, start=start, end=start + PAGE_SIZE - 1)
        products = _products(shop, reader.get(path))
        items += [item for product in products for item in parse_product(shop, product)]
        if len(products) < PAGE_SIZE:
            return items
    raise SourceError(shop.name, f"section {section} has more than {MAX_PAGES} pages")


def parse_page(shop: Shop, text: str) -> list[ShopItem]:
    """The products in stock on one catalogue page. A page we cannot read is a SourceError."""
    return [item for product in _products(shop, text) for item in parse_product(shop, product)]


def _products(shop: Shop, text: str) -> list[dict[str, Any]]:
    try:
        # Prices are read as Decimal straight from the text, never through float.
        page = json.loads(text, parse_float=Decimal, parse_int=Decimal)
    except ValueError as error:
        raise SourceError(shop.name, f"the catalogue page is not JSON ({error})") from error
    if not isinstance(page, list) or not all(isinstance(p, dict) for p in page):
        raise SourceError(shop.name, "the catalogue page is not a list of products")
    return page


def parse_product(shop: Shop, product: dict[str, Any]) -> list[ShopItem]:
    """One item for each different title among the product's versions in stock, at the lowest
    price among them. Versions that differ only in color share a title."""
    name = " ".join(str(product.get("productName") or "").split())
    product_id = str(product.get("productId") or "")
    url = str(product.get("link") or "")
    if not name or not product_id:
        raise SourceError(shop.name, "a product has no name or number")
    link = urlsplit(url)
    if link.scheme != "https" or link.hostname != urlsplit(shop.base_url).hostname:
        raise SourceError(shop.name, f"the product {name!r} has the link {url!r}")
    prices: dict[str, Decimal] = {}
    for version in _list(shop, product, "items", name):
        price = _price_in_stock(shop, version, name)
        if price is not None:
            title = version_title(name, str(version.get("name") or ""))
            prices[title] = min(price, prices.get(title, price))
    return [ShopItem(shop.name, product_id, t, p, url) for t, p in prices.items()]


def version_title(product_name: str, version_name: str) -> str:
    """The product's name, plus any storage that only the version's name says.

    Siman puts 128 GB and 256 GB under one product whose name has no storage. Adding it keeps them
    apart. When the product's name already says another storage, the title gets two, and matching
    gives it no key, so an unclear product is never matched.
    """
    have = {_storage(m) for m in STORAGE.finditer(product_name)}
    extra = dict.fromkeys(_storage(m) for m in STORAGE.finditer(version_name))
    return " ".join([product_name, *(s for s in extra if s not in have)])


def _storage(match: re.Match[str]) -> str:
    return match.group(1) + match.group(2).upper()


def _price_in_stock(shop: Shop, version: dict[str, Any], name: str) -> Decimal | None:
    """The lowest price of a seller who has the version in stock, or None."""
    prices = []
    for seller in _list(shop, version, "sellers", name):
        offer = seller.get("commertialOffer")
        if not isinstance(offer, dict):
            raise SourceError(shop.name, f"a version of {name!r} has a seller without an offer")
        price, units = offer.get("Price"), offer.get("AvailableQuantity")
        if not isinstance(price, Decimal) or not isinstance(units, Decimal):
            raise SourceError(shop.name, f"a version of {name!r} has no price or stock")
        if offer.get("IsAvailable") is True and units > 0 and 0 < price < NO_PRICE_FROM:
            prices.append(price.quantize(Decimal("0.01")))
    return min(prices, default=None)


def _list(shop: Shop, parent: dict[str, Any], key: str, name: str) -> list[dict[str, Any]]:
    value = parent.get(key)
    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        raise SourceError(shop.name, f"the product {name!r} has no list of {key}")
    return value
