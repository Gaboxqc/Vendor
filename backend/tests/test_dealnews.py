from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from app.sources.dealnews import FEEDS, Deal, parse_feed, read_deals, usual_price
from app.sources.fetch import PoliteReader, SourceError

# A real page of the Amazon electronics feed, read on 17 December 2026 and cut to 11 deals.
PAGE = (Path(__file__).parent / "data" / "dealnews_amazon_electronics.xml").read_text(
    encoding="utf-8"
)
DEALS = {deal.title: deal for deal in parse_feed(PAGE)}


def utc(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=UTC)


def find(start: str) -> Deal:
    [deal] = [d for title, d in DEALS.items() if title.startswith(start)]
    return deal


def test_every_amazon_deal_on_the_saved_page_is_read() -> None:
    assert len(DEALS) == 11


# title, price, usual price, end date in UTC: checked by hand against the saved page.
EXPECTED = [
    ("Anker Soundcore Boom 2", "85.00", "130", "2027-03-16 20:08:35"),  # "down from $130"
    ("EcoFlow Rapid 25,000mAh", "47.00", "86", "2027-03-16 21:05:58"),  # "down from $86"
    ("Anker SOLIX S2000", "700.00", "1199", "2027-03-15 21:46:36"),  # "down from $1,199"
    ("Jomgand K15 2500A", "23.98", "50", "2026-12-22 05:00:00"),  # "the $50 list price"
    ("Handheld Digital Microscope", "22.19", "39.99", "2026-12-23 05:00:00"),  # list price
    ("Sainlogic 12-in-1", "90.00", "130", "2027-03-16 21:44:22"),  # "$40 off"
    ("TempPro TempAir Plus", "26.00", "40", "2027-03-16 20:54:10"),  # "$14 off"
    ("Amazon Echo Show 15", "230.00", "350", "2027-03-15 21:17:58"),  # "$120 off"
    ('Samsung 65" QN70H', "720.00", None, "2027-03-16 15:33:57"),  # "best price by $80"
    ("Anytiti 60W 24V", "21.49", None, "2027-01-01 05:00:00"),  # only a coupon saving
    ("Timekettle LiveTalk", "94.00", None, "2026-12-25 04:59:00"),  # "$35 off ... of $94"
]


@pytest.mark.parametrize(
    ("start", "price", "usual", "ends"), EXPECTED, ids=[e[0] for e in EXPECTED]
)
def test_real_deal_has_the_right_price_usual_price_and_end_date(
    start: str, price: str, usual: str | None, ends: str
) -> None:
    deal = find(start)
    assert deal.price_usd == Decimal(price)
    assert deal.usual_usd == (Decimal(usual) if usual else None)
    assert deal.ends == utc(ends)
    assert deal.ends.tzinfo == UTC


def test_real_deal_has_title_link_image_and_post_date_in_utc() -> None:
    deal = find("EcoFlow Rapid")
    assert deal.title == (
        "EcoFlow Rapid 25,000mAh 170W Portable Power Bank w/ Dual 140W USB-C Ports"
        " for $47 + free shipping"
    )
    assert deal.posted == utc("2026-12-16 21:05:58")
    assert deal.url.startswith("https://www.dealnews.com/")
    assert deal.image_url is not None
    assert deal.image_url.startswith("https://d.dlnws.com/")


def feed(*items: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0" xmlns:dealnews="https://www.dealnews.com/ns/rss/1.1.htm">'
        f"<channel><title>t</title>{''.join(items)}</channel></rss>"
    )


def item(
    title: str = "JBL Flip 7 for $99",
    retailer: str = "Amazon",
    price: str = "99.00",
    expires: str = "2027-01-01T00:00:00-05:00",
    link: str = "https://www.dealnews.com/1.html",
    posted: str = "Wed, 16 Dec 2026 16:44:22 -0500",
) -> str:
    return (
        f"<item><title>{title}</title><link>{link}</link><description>x</description>"
        f"<pubDate>{posted}</pubDate><dealnews:retailer>{retailer}</dealnews:retailer>"
        f"<dealnews:expires>{expires}</dealnews:expires>"
        + (f"<dealnews:price>{price}</dealnews:price>" if price else "")
        + "</item>"
    )


def test_deals_from_other_shops_and_deals_without_a_price_are_left_out() -> None:
    deals = parse_feed(feed(item(), item(retailer="Best Buy"), item(price="")))
    assert [d.title for d in deals] == ["JBL Flip 7 for $99"]


def test_a_free_deal_is_left_out_and_the_rest_of_the_feed_is_kept() -> None:
    # A real feed on 17 December 2026 had an Amazon case for $0 with Prime.
    deals = parse_feed(feed(item(), item(price="0.00"), item(price="0")))
    assert [d.title for d in deals] == ["JBL Flip 7 for $99"]


def test_a_deal_without_an_end_date_is_kept_with_none() -> None:
    [deal] = parse_feed(feed(item(expires="")))
    assert deal.ends is None


@pytest.mark.parametrize(
    ("page", "says"),
    [
        ("<html><body>Access denied</body></html>", "not an RSS feed"),
        ("Service Unavailable", "not valid XML"),
        ('<?xml version="1.0"?><rss><channel>', "not valid XML"),
        ("", "not valid XML"),
        (feed(item(price="ninety")), "has the price 'ninety'"),
        (feed(item(price="-5.00")), "has the price '-5.00'"),
        (feed(item(expires="next week")), "has the end date 'next week'"),
        (feed(item(expires="2027-01-01T00:00:00")), "end date without a time zone"),
        (feed(item(posted="")), "has no post date"),
        (feed(item(title="")), "has no title"),
        (feed(item(link="http://www.dealnews.com/1.html")), "has no https link"),
    ],
)
def test_a_broken_page_gives_a_clear_error(page: str, says: str) -> None:
    with pytest.raises(SourceError) as error:
        parse_feed(page)
    assert error.value.site == "DealNews"
    assert says in str(error.value)


def test_usual_price_is_left_empty_when_the_description_is_unclear() -> None:
    price = Decimal("50")
    assert usual_price("Down from $80, was $90.", price) is None  # two different answers
    assert usual_price("Down from $40.", price) is None  # not above the price
    assert usual_price("The best price we could find by $20.", price) is None
    assert usual_price("It is $30 off. Down from $80.", price) == Decimal("80")  # stated wins
    assert usual_price("<b>$1,299.99 list price</b> Buy Now was $5", price) == Decimal("1299.99")


def reader_for(pages: dict[str, str]) -> PoliteReader:
    def answer(request: httpx.Request) -> httpx.Response:
        path = request.url.raw_path.decode()
        if path in pages:
            return httpx.Response(200, text=pages[path])
        return httpx.Response(404)

    client = httpx.Client(transport=httpx.MockTransport(answer))
    return PoliteReader("DealNews", "https://www.dealnews.com", client, sleep=lambda _: None)


def test_read_deals_reads_every_feed_and_drops_repeats() -> None:
    pages = {"/robots.txt": "User-agent: *\nDisallow: /admin/\n"}
    pages |= {path: feed() for path in FEEDS}
    pages[FEEDS[0]] = PAGE
    pages[FEEDS[1]] = PAGE  # the same deals again
    assert len(read_deals(reader_for(pages))) == 11


def test_zero_deals_in_every_feed_is_a_failure() -> None:
    pages = {"/robots.txt": ""} | {path: feed() for path in FEEDS}
    with pytest.raises(SourceError, match="no Amazon deals"):
        read_deals(reader_for(pages))


def test_a_feed_that_fails_fails_the_whole_read() -> None:
    pages = {"/robots.txt": ""} | {path: feed() for path in FEEDS[:-1]}
    with pytest.raises(SourceError, match="answered 404"):
        read_deals(reader_for(pages))
