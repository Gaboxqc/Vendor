from datetime import date, timedelta
from decimal import Decimal

from app.rule import LocalPrice, Verdict, decide, shipping

TODAY = date(2026, 12, 17)
SPEAKER_PRICES = [LocalPrice(Decimal("6500"), TODAY)]
PHONE_PRICES = [LocalPrice(Decimal("12000"), TODAY)]


def speaker(amazon: str, prices: list[LocalPrice] = SPEAKER_PRICES) -> Verdict:
    answer = decide(Decimal(amazon), Decimal("1.2"), False, prices, TODAY)
    return answer.verdict


def test_first_example_is_a_buy_with_its_maximum_and_profit() -> None:
    answer = decide(Decimal("99"), Decimal("1.2"), False, SPEAKER_PRICES, TODAY)

    assert answer.verdict == Verdict.BUY
    assert answer.shipping_usd == Decimal("8.40")
    assert answer.max_usd == Decimal("119.82")
    assert answer.profit_usd == Decimal("52.88")
    assert answer.sell_nio == Decimal("5980.00")


def test_same_product_at_130_is_a_skip() -> None:
    assert speaker("130") == Verdict.SKIP


def test_phone_example_is_a_buy_with_its_maximum() -> None:
    answer = decide(Decimal("200"), Decimal("0.5"), True, PHONE_PRICES, TODAY)

    assert answer.verdict == Verdict.BUY
    assert answer.shipping_usd == Decimal("35.00")
    assert answer.max_usd == Decimal("203.75")


def test_price_exactly_at_the_maximum_is_a_buy() -> None:
    assert speaker("119.82") == Verdict.BUY


def test_one_cent_over_the_maximum_is_a_skip() -> None:
    assert speaker("119.83") == Verdict.SKIP


def test_phone_shipping_ignores_weight() -> None:
    assert shipping(Decimal("3"), True) == Decimal("35.00")
    assert shipping(Decimal("3"), False) == Decimal("21.00")


def test_no_local_price_needs_a_price() -> None:
    answer = decide(Decimal("99"), Decimal("1.2"), False, [], TODAY)

    assert answer.verdict == Verdict.PRICE_NEEDED
    assert answer.max_usd is None
    assert answer.profit_usd is None


def test_used_price_does_not_count() -> None:
    used = [LocalPrice(Decimal("6500"), TODAY, is_new=False)]

    assert speaker("99", used) == Verdict.PRICE_NEEDED


def test_price_31_days_old_does_not_count() -> None:
    old = [LocalPrice(Decimal("6500"), TODAY - timedelta(days=31))]

    assert speaker("99", old) == Verdict.PRICE_NEEDED


def test_price_exactly_30_days_old_still_counts() -> None:
    edge = [LocalPrice(Decimal("6500"), TODAY - timedelta(days=30))]

    assert speaker("99", edge) == Verdict.BUY


def test_cheapest_counting_price_wins() -> None:
    prices = [
        LocalPrice(Decimal("9000"), TODAY),
        LocalPrice(Decimal("6500"), TODAY - timedelta(days=3)),
        LocalPrice(Decimal("4000"), TODAY - timedelta(days=40)),
        LocalPrice(Decimal("3000"), TODAY, is_new=False),
    ]

    answer = decide(Decimal("99"), Decimal("1.2"), False, prices, TODAY)

    assert answer.max_usd == Decimal("119.82")
    assert answer.sell_nio == Decimal("5980.00")


def test_cheap_product_uses_the_15_dollar_minimum() -> None:
    # C$1,000 sells at $25.1199...: 25% would allow $17.69, the $15 minimum only $7.1199...,
    # which rounds down to $7.11.
    answer = decide(Decimal("5"), Decimal("0"), False, [LocalPrice(Decimal("1000"), TODAY)], TODAY)

    assert answer.max_usd == Decimal("7.11")
