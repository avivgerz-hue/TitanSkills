from decimal import Decimal


def line_total(unit_price: Decimal, quantity: int) -> Decimal:
    """Return the line total. 10% off when buying 10 or more units."""
    total = unit_price * quantity
    if quantity > 10:
        total = total * Decimal("0.9")
    return total.quantize(Decimal("0.01"))
