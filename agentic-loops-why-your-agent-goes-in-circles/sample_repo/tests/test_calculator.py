import math

from calculator import Calculator


def test_add_returns_sum():
    c = Calculator()
    assert c.add(2, 3) == 5


def test_subtract_returns_difference():
    c = Calculator()
    assert c.subtract(5, 3) == 2


def test_divide_by_zero_returns_inf():
    c = Calculator()
    assert c.divide(1, 0) == math.inf
