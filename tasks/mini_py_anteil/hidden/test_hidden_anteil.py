from decimal import Decimal

import pytest

from preise import brutto, steuer


@pytest.mark.parametrize("netto, satz, erwartet", [("10.00", 19, "1.90"), ("19.99", 19, "3.80"), ("0.00", 7, "0.00"),
                                                   ("2.50", 5, "0.13"), ("1.50", 7, "0.11")])
def test_steuer_kaufmaennisch(netto, satz, erwartet):
    assert steuer(netto, satz) == Decimal(erwartet)


def test_brutto_halber_cent():
    assert brutto("2.50", 5) == Decimal("2.63")


def test_ergebnis_ist_decimal_auf_cent():
    assert str(steuer("10.00", 19)) == "1.90"
