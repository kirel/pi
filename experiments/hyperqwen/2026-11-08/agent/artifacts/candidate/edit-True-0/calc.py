from decimal import Decimal, ROUND_HALF_UP


def net_cents(price_cents, discount_percent):
    """Round HALF_UP to integer cents using Decimal; validate 0<=discount<=100."""
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("discount_percent must be between 0 and 100")
    factor = Decimal(1) - Decimal(discount_percent) / Decimal(100)
    return int((Decimal(price_cents) * factor).quantize(Decimal(1), rounding=ROUND_HALF_UP))
