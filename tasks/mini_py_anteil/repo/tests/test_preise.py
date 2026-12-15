from decimal import Decimal

from preise import brutto, steuer


def test_steuer_glatt():
    assert steuer("10.00", 19) == Decimal("1.90")


def test_steuer_null():
    assert steuer("0.00", 7) == Decimal("0.00")


def test_brutto():
    assert brutto("19.99", 19) == Decimal("23.79")
