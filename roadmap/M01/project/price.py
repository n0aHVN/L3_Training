"""Price helpers of a small shop."""


def discount(price, percent):
    """Price after a discount."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return round(price * (100 - percent) / 100, 2)


def addTax(amount, rate=0.1):
    """Amount with tax."""
    return round(amount * (1 + rate), 2)


def total(prices):
    """Sum of the prices."""
    if not prices:
        return None
    return round(sum(prices), 2)
