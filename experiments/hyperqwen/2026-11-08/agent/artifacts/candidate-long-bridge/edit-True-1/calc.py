from decimal import Decimal, ROUND_HALF_UP


def net_cents(price_cents, discount_percent):
    """Round HALF_UP to integer cents using Decimal; validate 0<=discount<=100."""
    if not (0 <= discount_percent <= 100):
        raise ValueError(
            f"discount_percent must be between 0 and 100, got {discount_percent}"
        )
    result = (
        Decimal(price_cents) * (Decimal(1) - Decimal(discount_percent) / 100)
    )
    return int(result.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
