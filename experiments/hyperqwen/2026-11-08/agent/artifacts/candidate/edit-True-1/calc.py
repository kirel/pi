from decimal import Decimal, ROUND_HALF_UP


def net_cents(price_cents, discount_percent):
    """Round HALF_UP to integer cents using Decimal; validate 0<=discount<=100."""
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("discount_percent must be within 0..100")
    net = (
        Decimal(price_cents)
        * Decimal(100 - discount_percent)
        / Decimal(100)
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(net)
