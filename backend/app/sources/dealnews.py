"""Reads Amazon deals from DealNews's RSS feeds.

The feed gives the title, price, post date and end date as fields. The usual price is only in the
description, in a few ways of writing it ("down from $86", "$40 off", "the $50 list price"). When
those disagree or none fits, the usual price is left empty rather than guessed. See decision 012.
"""

import html
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

from app.sources.fetch import PoliteReader, SourceError

SITE = "DealNews"
BASE_URL = "https://www.dealnews.com"
NS = {"dealnews": "https://www.dealnews.com/ns/rss/1.1.htm", "media": "http://search.yahoo.com/mrss/"}

# The Amazon electronics feed, plus searches for the products worth reselling.
SEARCHES = [
    "airpods", "iphone", "ipad", "apple watch", "macbook", "samsung galaxy", "jbl", "bose",
    "sony headphones", "beats", "nintendo switch", "kindle", "xbox", "playstation", "garmin",
]
FEEDS = ["/c142/Electronics/s313/Amazon/?rss=1"] + [
    f"/?search={quote_plus(q)}&rss=1" for q in SEARCHES
]

MONEY = r"\$\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{2}))?"
# Phrases that state the usual price itself.
STATED = [
    re.compile(r"\bdown from " + MONEY, re.I),
    re.compile(r"\bwas " + MONEY, re.I),
    re.compile(MONEY + r" (?:list|regular|usual) price\b", re.I),
    re.compile(r"\b(?:list|regular|usual) price (?:of|is) " + MONEY, re.I),
]
# "$40 off": the usual price is the deal price plus this.
SAVED = re.compile(MONEY + r" off\b", re.I)


@dataclass(frozen=True)
class Deal:
    title: str
    price_usd: Decimal
    usual_usd: Decimal | None
    posted: datetime
    ends: datetime | None
    url: str
    image_url: str | None


def read_deals(reader: PoliteReader) -> list[Deal]:
    """Every Amazon deal priced above $0 in the feeds, without repeats. Zero deals is a failure."""
    deals: dict[str, Deal] = {}
    for path in FEEDS:
        for deal in parse_feed(reader.get(path)):
            deals.setdefault(deal.url, deal)
    if not deals:
        raise SourceError(SITE, "the feeds had no Amazon deals with a price")
    return list(deals.values())


def parse_feed(text: str) -> list[Deal]:
    """The Amazon deals with a price on one feed page. A page we cannot read is a SourceError."""
    try:
        # The feed comes from one known site over HTTPS, and Python's XML reader refuses entity
        # expansion attacks by itself (expat 2.4.1 and later), so defusedxml is not needed.
        root = ET.fromstring(text)  # noqa: S314
    except ET.ParseError as error:
        raise SourceError(SITE, f"the feed is not valid XML ({error})") from error
    channel = root.find("channel")
    if root.tag != "rss" or channel is None:
        raise SourceError(SITE, "the page is not an RSS feed")
    deals = []
    for item in channel.findall("item"):
        retailer = (item.findtext("dealnews:retailer", "", NS) or "").strip().lower()
        price_text = (item.findtext("dealnews:price", "", NS) or "").strip()
        # A free deal is a real deal, but there is nothing to resell, so it is left out like one
        # without a price. Any other price that is not above zero still means a broken feed.
        if retailer.startswith("amazon") and price_text and not _is_free(price_text):
            deals.append(_deal(item, price_text))
    return deals


def _deal(item: ET.Element, price_text: str) -> Deal:
    title = " ".join((item.findtext("title") or "").split())
    if not title:
        raise SourceError(SITE, "a deal has no title")
    price = _money(price_text, title)
    url = (item.findtext("link") or "").strip()
    if not url.startswith("https://"):
        raise SourceError(SITE, f"the deal {title!r} has no https link")
    image = item.find("media:content", NS)
    image_url = image.get("url", "") if image is not None else ""
    return Deal(
        title=title,
        price_usd=price,
        usual_usd=usual_price(item.findtext("description") or "", price),
        posted=_posted(item.findtext("pubDate"), title),
        ends=_date(item.findtext("dealnews:expires", None, NS), title, "end date", iso=True),
        url=url,
        image_url=image_url if image_url.startswith("https://") else None,
    )


def _is_free(text: str) -> bool:
    try:
        return Decimal(text.replace(",", "")) == 0
    except InvalidOperation:
        return False


def _money(text: str, title: str) -> Decimal:
    try:
        value = Decimal(text.replace(",", ""))
    except InvalidOperation:
        value = Decimal(-1)
    if not value.is_finite() or value <= 0:
        raise SourceError(SITE, f"the deal {title!r} has the price {text!r}")
    return value


def _posted(text: str | None, title: str) -> datetime:
    posted = _date(text, title, "post date", iso=False)
    if posted is None:
        raise SourceError(SITE, f"the deal {title!r} has no post date")
    return posted


def _date(text: str | None, title: str, what: str, *, iso: bool) -> datetime | None:
    """`pubDate` is written as in email (RFC 2822), `expires` as ISO 8601. Empty is None."""
    text = (text or "").strip()
    if not text:
        return None
    try:
        value = datetime.fromisoformat(text) if iso else parsedate_to_datetime(text)
    except ValueError as error:
        raise SourceError(SITE, f"the deal {title!r} has the {what} {text!r}") from error
    if value.tzinfo is None:
        raise SourceError(SITE, f"the deal {title!r} has a {what} without a time zone")
    return value.astimezone(UTC)


def usual_price(description: str, price: Decimal) -> Decimal | None:
    """The usual price written in a deal's description, or None if it is missing or unclear."""
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", description)).split())
    text = text.split("Buy Now", 1)[0]  # what follows is the feature list, not prices
    stated = {_amount(m) for pattern in STATED for m in pattern.finditer(text)}
    candidates = stated or {price + _amount(m) for m in SAVED.finditer(text)}
    if len(candidates) != 1:
        return None
    usual = candidates.pop()
    return usual if usual > price else None


def _amount(match: re.Match[str]) -> Decimal:
    return Decimal(match.group(1).replace(",", "") + "." + (match.group(2) or "00"))
