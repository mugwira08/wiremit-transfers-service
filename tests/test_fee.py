from decimal import Decimal

import pytest

from app.fee import calculate_fee, calculate_total


@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
    ],
)
def test_expected_fees(amount, expected):
    assert calculate_fee(amount) == Decimal(expected)


def test_works_with_float_input():
    assert calculate_fee(66.67) == Decimal("2.00")


def test_rounds_to_two_decimals():
    # 3% of 123.45 is 3.7035, which should round to 3.70
    assert calculate_fee("123.45") == Decimal("3.70")


def test_rejects_zero_and_negative():
    with pytest.raises(ValueError):
        calculate_fee(0)
    with pytest.raises(ValueError):
        calculate_fee(-5)


def test_total_is_amount_plus_fee():
    assert calculate_total("100.00") == Decimal("103.00")