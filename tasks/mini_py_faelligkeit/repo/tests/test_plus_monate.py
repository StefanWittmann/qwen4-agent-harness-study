from datetime import date

from fristen import plus_monate


def test_ein_monat():
    assert plus_monate(date(2026, 3, 15), 1) == date(2026, 4, 15)


def test_ueber_den_jahreswechsel():
    assert plus_monate(date(2026, 11, 10), 2) == date(2027, 1, 10)


def test_null_monate():
    assert plus_monate(date(2026, 6, 1), 0) == date(2026, 6, 1)
