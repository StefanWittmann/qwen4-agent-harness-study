from datetime import date

from buchungen import im_zeitraum, summe

BUCHUNGEN = [(date(2026, 2, 28), 500), (date(2026, 3, 1), 1000), (date(2026, 3, 15), -250), (date(2026, 4, 2), 70)]


def test_mitte_des_monats():
    assert im_zeitraum(BUCHUNGEN, date(2026, 3, 10), date(2026, 3, 20)) == [(date(2026, 3, 15), -250)]


def test_erster_tag_gehoert_dazu():
    assert summe(BUCHUNGEN, date(2026, 3, 1), date(2026, 3, 20)) == 750
