from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")      # 3%
MIN_FEE = Decimal("2.00")       # minimum fee in USD
CENT = Decimal("0.01")          # used to round to 2 decimal places


def calculate_fee(amount):
    """Return the fee for a transfer amount: 3% with a minimum of USD 2.00."""
    # Convert via str so 66.67 becomes exactly Decimal("66.67"),
    # not a messy float value.
    amount = Decimal(str(amount))

    if amount <= 0:
        raise ValueError("Amount must be greater than zero")

    fee = amount * FEE_RATE
    if fee < MIN_FEE:
        fee = MIN_FEE

    return fee.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_total(amount):
    """Return the amount plus the fee."""
    amount = Decimal(str(amount))
    return amount + calculate_fee(amount)