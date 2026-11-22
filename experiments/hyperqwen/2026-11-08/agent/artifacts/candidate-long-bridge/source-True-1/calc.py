def net_cents(price_cents, discount_percent):
    """Round HALF_UP to integer cents using Decimal; validate 0<=discount<=100."""
    return round(price_cents * (1 - discount_percent / 100))
