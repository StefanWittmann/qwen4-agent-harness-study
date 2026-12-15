from datetime import date

from buchungen import im_zeitraum, summe

BUCHUNGEN = [(date(2026, 2, 28), 500), (date(2026, 3, 1), 1000), (date(2026, 3, 15), -250), (date(2026, 3, 31), 40),
             (date(2026, 4, 2), 70)]


def test_erster_tag():
    assert summe(BUCHUNGEN, date(2026, 3, 1), date(2026, 3, 20)) == 750


def test_letzter_tag_gehoert_dazu():
    assert summe(BUCHUNGEN, date(2026, 3, 1), date(2026, 3, 31)) == 790


def test_ein_einziger_tag():
    assert im_zeitraum(BUCHUNGEN, date(2026, 2, 28), date(2026, 2, 28)) == [(date(2026, 2, 28), 500)]
