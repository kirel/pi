from decimal import Decimal, ROUND_HALF_UP


def net_cents(price_cents, discount_percent):
    """Round HALF_UP to integer cents using Decimal; validate 0<=discount<=100."""
    dp = Decimal(discount_percent)
    if not (Decimal(0) <= dp <= Decimal(100)):
        raise ValueError("discount_percent must be between 0 and 100")
    return int((Decimal(price_cents) * (Decimal(1) - dp / Decimal(100))).quantize(Decimal(1), rounding=ROUND_HALF_UP))
