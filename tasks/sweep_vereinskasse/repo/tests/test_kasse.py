from datetime import date

from kasse.beitrag import anteilige_monate, beitrag, jahresbeitrag
from kasse.bericht import beitragsliste
from kasse.geld import format_euro, parse_euro
from kasse.mitglieder import Mitglied, alter


def test_parse_und_format():
    assert parse_euro("12,50") == 1250
    assert parse_euro("7") == 700
    assert format_euro(123450) == "1.234,50 €"


def test_alter_vor_und_nach_dem_geburtstag():
    assert alter(date(2000, 6, 15), date(2026, 6, 1)) == 25
    assert alter(date(2000, 6, 15), date(2026, 7, 1)) == 26


def test_jahresbeitrag_jugend_und_voll():
    assert jahresbeitrag(12) == 3000
    assert jahresbeitrag(40) == 6000
    assert jahresbeitrag(70) == 4200


def test_volles_jahr():
    assert anteilige_monate(date(2020, 5, 1), 2026) == 12
    assert beitrag(Mitglied("Anna", date(1980, 3, 3), date(2019, 1, 1)), 2026) == 6000


def test_bericht():
    mitglieder = [Mitglied("Bernd", date(1980, 3, 3), date(2019, 1, 1)),
                  Mitglied("anna", date(2010, 3, 3), date(2019, 1, 1))]
    assert beitragsliste(mitglieder, 2026) == ["anna: 30,00 €", "Bernd: 60,00 €", "Summe: 90,00 €"]
