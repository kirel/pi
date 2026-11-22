from decimal import Decimal, ROUND_HALF_UP


def net_cents(price_cents, discount_percent):
    """Round HALF_UP to integer cents using Decimal; validate 0<=discount<=100."""
    if not 0 <= discount_percent <= 100:
        raise ValueError(f"discount_percent out of range 0..100: {discount_percent}")
    price = Decimal(price_cents)
    factor = 1 - Decimal(discount_percent) / Decimal(100)
    return int((price * factor).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
