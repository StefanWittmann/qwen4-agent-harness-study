from datetime import date

from fristen import zahlungsziel


def test_zahlungsziel_ueber_monatsgrenze():
    assert zahlungsziel(date(2026, 1, 20), 14) == date(2026, 2, 3)
