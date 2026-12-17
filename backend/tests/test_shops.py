import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.matching import product_key
from app.sources.fetch import PoliteReader, SourceError
from app.sources.shops import (
    PAGE_SIZE,
    SEARCH,
    SIMAN,
    WALMART,
    Shop,
    ShopItem,
    parse_page,
    read_shop,
    version_title,
)

# Real catalogue pages read on 17 December 2026, cut to a few products each and to the fields the
# reader uses. Values are unchanged. Siman: a phone in 5 versions, a phone with 128 GB and 256 GB
# under one name, a power bank, and earbuds with a version in stock at the C$10,000,000 placeholder
# price. Walmart: three products in stock and two out of stock at C$0.
DATA = Path(__file__).parent / "data"
SIMAN_PAGE = (DATA / "siman_catalogue.json").read_text(encoding="utf-8")
WALMART_PAGE = (DATA / "walmart_catalogue.json").read_text(encoding="utf-8")


def prices(shop: Shop, page: str) -> dict[str, Decimal]:
    return {item.title: item.price_nio for item in parse_page(shop, page)}


def test_siman_gives_the_right_prices_for_versions_in_stock() -> None:
    # Checked by hand against the saved page.
    assert prices(SIMAN, SIMAN_PAGE) == {
        # 4 colors in stock at the same price; a fifth, unpriced and with no units, is left out.
        'Celular Samsung S26 Ultra 5G 6.9" (17.53 cm) 12GB RAM 256GB ROM': Decimal("55999.13"),
        # Only two 128 GB versions are in stock. Every 256 GB version is sold out.
        'Celular Samsung Galaxy A57 8GB RAM Pantalla 6.7" (17.02 cm)Octa-Core Cámara Trasera'
        " Triple 50MP 128GB": Decimal("20998.88"),
        "Power bank I2Go 10,000mAh 10W": Decimal("649.00"),
        # The beige version has 1 unit at C$10,000,000: a placeholder, not a price.
        "Audífono inalámbrico deportivo open ear JBL Sense lite": Decimal("2878.88"),
    }


def test_walmart_gives_the_right_prices_and_leaves_out_products_out_of_stock() -> None:
    assert prices(WALMART, WALMART_PAGE) == {
        "Celular Tecno Spark 50 8256 5G 4GB RAM 256GB de Almacenamiento": Decimal("6229.30"),
        "SmartWatch Xiaomi XIA BAND 9 ACT 46 mm bluetooth": Decimal("1143.20"),
        "Control PlayStation 5 Dualsense original Color Morado Galactico": Decimal("3795.00"),
    }


def test_an_item_has_its_shop_product_number_and_link() -> None:
    [item] = [i for i in parse_page(WALMART, WALMART_PAGE) if "Xiaomi" in i.title]
    assert item == ShopItem(
        shop="Walmart",
        product_id=item.product_id,
        title="SmartWatch Xiaomi XIA BAND 9 ACT 46 mm bluetooth",
        price_nio=Decimal("1143.20"),
        url="https://www.walmart.com.ni/xiaomi-watch-band9-active-ni5827-2-7/p",
    )
    assert item.product_id.isdigit()


def test_storage_named_only_by_the_version_keeps_it_apart_and_matchable() -> None:
    name = 'Celular Samsung Galaxy A57 8GB RAM Pantalla 6.7" (17.02 cm)'
    assert product_key(name) is not None
    assert product_key(name).storage is None  # type: ignore[union-attr]
    small = version_title(name, 'CELULAR 6.7" A57 8GB RAM 128GB ROM-LIGHT BLUE')
    large = version_title(name, 'CELULAR 6.7" A57 8GB RAM 256GB ROM-GRIS')
    assert small == name + " 128GB"
    assert product_key(small).storage == "128gb"  # type: ignore[union-attr]
    assert product_key(large).storage == "256gb"  # type: ignore[union-attr]


def test_a_version_that_contradicts_the_product_name_gets_no_key() -> None:
    title = version_title("Celular Samsung Galaxy S25 256GB", "CELULAR S25 128GB NEGRO")
    assert title == "Celular Samsung Galaxy S25 256GB 128GB"
    assert product_key(title) is None


def test_a_version_that_repeats_the_product_name_adds_nothing() -> None:
    name = 'Celular Samsung S26 Ultra 5G 6.9" (17.53 cm) 12GB RAM 256GB ROM'
    assert version_title(name, 'CELULAR 17.52 cm (6.9") S26 ULTRA 12GB RAM 256GB ROM NEGRO') == name
    assert version_title("Powerbank", "Powerbank 10000 Mah") == "Powerbank"


def product(
    name: str = "Bocina JBL Flip 7",
    price: Any = 2999.0,
    units: Any = 5,
    available: Any = True,
    link: str = "https://ni.siman.com/flip-7/p",
    product_id: str = "1",
) -> dict[str, Any]:
    offer = {
        "Price": price, "ListPrice": price, "AvailableQuantity": units, "IsAvailable": available
    }
    return {
        "productId": product_id,
        "productName": name,
        "link": link,
        "items": [{"itemId": "9", "name": name, "sellers": [{"commertialOffer": offer}]}],
    }


def page(*products: dict[str, Any]) -> str:
    return json.dumps(list(products))


@pytest.mark.parametrize(
    ("price", "units", "available"),
    [(2999.0, 0, False), (2999.0, 0, True), (2999.0, 3, False), (0.0, 3, True),
     (10000000.0, 3, True)],
)
def test_a_version_without_units_without_a_price_or_unavailable_is_left_out(
    price: float, units: int, available: bool
) -> None:
    assert parse_page(SIMAN, page(product(price=price, units=units, available=available))) == []


def test_the_lowest_price_among_sellers_and_versions_with_the_same_title_wins() -> None:
    item = product()
    offer = item["items"][0]["sellers"][0]["commertialOffer"]
    item["items"][0]["sellers"].append({"commertialOffer": offer | {"Price": 2899.5}})
    item["items"].append(item["items"][0] | {"name": "Bocina JBL Flip 7 Roja"})
    [found] = parse_page(SIMAN, page(item))
    assert found.price_nio == Decimal("2899.50")


@pytest.mark.parametrize(
    ("text", "says"),
    [
        ("<html><body>Access denied</body></html>", "not JSON"),
        ("", "not JSON"),
        ('{"error": "busy"}', "not a list of products"),
        ("[1, 2]", "not a list of products"),
        (page(product(name="")), "no name or number"),
        (page(product(product_id="")), "no name or number"),
        (page(product(link="http://ni.siman.com/flip-7/p")), "has the link"),
        (page(product(link="https://evil.example/flip-7/p")), "has the link"),
        (page(product(price="2999")), "no price or stock"),
        (page(product(units=None)), "no price or stock"),
        (page({**product(), "items": None}), "no list of items"),
    ],
)
def test_a_broken_page_gives_a_clear_error(text: str, says: str) -> None:
    with pytest.raises(SourceError) as error:
        parse_page(SIMAN, text)
    assert error.value.site == "Siman"
    assert says in str(error.value)


def path(shop: Shop, section: str, page_number: int) -> str:
    start = page_number * PAGE_SIZE
    return SEARCH.format(section=section, start=start, end=start + PAGE_SIZE - 1)


def reader_for(shop: Shop, pages: dict[str, str], robots: str = "") -> PoliteReader:
    requested: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        asked = request.url.raw_path.decode()
        requested.append(asked)
        if asked == "/robots.txt":
            return httpx.Response(200, text=robots)
        if asked in pages:
            return httpx.Response(206, text=pages[asked])
        return httpx.Response(404)

    client = httpx.Client(transport=httpx.MockTransport(answer))
    reader = PoliteReader(shop.name, shop.base_url, client, sleep=lambda _: None)
    reader.requested = requested  # type: ignore[attr-defined]
    return reader


def empty_sections(shop: Shop) -> dict[str, str]:
    return {path(shop, section, 0): "[]" for section in shop.sections}


def test_read_shop_reads_every_section_and_drops_repeats() -> None:
    pages = empty_sections(WALMART)
    pages[path(WALMART, "13/106", 0)] = WALMART_PAGE
    pages[path(WALMART, "13/110", 0)] = WALMART_PAGE  # a product listed in two sections
    assert len(read_shop(reader_for(WALMART, pages), WALMART)) == 3


def test_read_shop_turns_pages_until_one_comes_back_short() -> None:
    full = page(*(product(name=f"Bocina JBL Flip {n}", product_id=str(n)) for n in range(50)))
    pages = empty_sections(SIMAN)
    pages[path(SIMAN, "35/94", 0)] = full
    pages[path(SIMAN, "35/94", 1)] = SIMAN_PAGE
    reader = reader_for(SIMAN, pages)
    assert len(read_shop(reader, SIMAN)) == 54
    asked = reader.requested  # type: ignore[attr-defined]
    assert path(SIMAN, "35/94", 1) in asked
    assert path(SIMAN, "35/94", 2) not in asked


def test_zero_products_in_stock_is_a_failure() -> None:
    pages = empty_sections(WALMART)
    pages[path(WALMART, "13/106", 0)] = page(product(units=0, link="https://www.walmart.com.ni/x/p"))
    with pytest.raises(SourceError, match="no products in stock"):
        read_shop(reader_for(WALMART, pages), WALMART)


def test_a_section_that_fails_fails_the_whole_read() -> None:
    pages = empty_sections(SIMAN)
    pages[path(SIMAN, "35/92", 0)] = SIMAN_PAGE
    del pages[path(SIMAN, "35/95", 0)]
    with pytest.raises(SourceError, match="answered 404"):
        read_shop(reader_for(SIMAN, pages), SIMAN)


def test_robots_txt_that_forbids_the_catalogue_stops_the_shop() -> None:
    pages = empty_sections(SIMAN)
    with pytest.raises(SourceError, match=r"robots\.txt does not allow"):
        read_shop(reader_for(SIMAN, pages, robots="User-agent: *\nDisallow: /api/\n"), SIMAN)
