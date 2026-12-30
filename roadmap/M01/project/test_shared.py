from price import addTax, discount, total


def test_a_full_order():
    assert addTax(discount(total([20, 30]), 10)) == 49.5
