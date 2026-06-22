"""Money handling. The one rule: it's Decimal, never float. Floats can't even
represent 0.10 exactly, and that is not a property you want anywhere near someone's
bank balance."""
from decimal import ROUND_HALF_UP, Decimal

TWO_PLACES = Decimal("0.01")


def to_money(value) -> Decimal:
    """Turn whatever came in into a clean 2-decimal-place amount.

    Note the str() first: Decimal(0.1) keeps the float's rounding error, but
    Decimal("0.1") doesn't, so I always go via the string.
    """
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def usage_percentage(spent: Decimal, limit: Decimal) -> float:
    """How much of the limit has been spent, as a fraction (1.0 means bang on 100%)."""
    if limit is None or Decimal(str(limit)) <= 0:
        raise ValueError("Monthly limit must be greater than zero")
    return float(Decimal(str(spent)) / Decimal(str(limit)))
