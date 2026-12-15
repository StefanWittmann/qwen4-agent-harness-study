"""Verborgene Abnahme: je Fehler eine Gruppe test_bugN_*, dazu test_regression_* für das, was schon lief."""
from datetime import date

from kasse.beitrag import anteilige_monate, beitrag, jahresbeitrag
from kasse.bericht import beitragsliste
from kasse.geld import format_euro, parse_euro
from kasse.mitglieder import Mitglied, alter


# Fehler 1: eine Nachkommastelle sind Zehntel-Euro ("1.234,5" -> 123450)
def test_bug1_eine_nachkommastelle():
    assert parse_euro("1.234,5") == 123450
    assert parse_euro("0,5") == 50
    assert parse_euro("-2,5") == -250


# Fehler 2: am Geburtstag zählt das neue Lebensjahr
def test_bug2_alter_am_geburtstag():
    assert alter(date(2000, 6, 15), date(2026, 6, 15)) == 26
    assert alter(date(2008, 1, 1), date(2026, 1, 1)) == 18


def test_bug2_beitrag_wird_am_18_geburtstag_voll():
    assert beitrag(Mitglied("Lena", date(2008, 1, 1), date(2019, 1, 1)), 2026) == 6000


# Fehler 3: Seniorenermäßigung kaufmännisch gerundet
def test_bug3_senioren_kaufmaennisch():
    assert jahresbeitrag(70, 3005) == 2104
    assert jahresbeitrag(65, 1005) == 704


# Fehler 4: Eintrittsmonat zählt voll mit
def test_bug4_eintrittsmonat_zaehlt():
    assert anteilige_monate(date(2026, 3, 10), 2026) == 10
    assert anteilige_monate(date(2026, 12, 1), 2026) == 1
    assert anteilige_monate(date(2026, 1, 1), 2026) == 12


def test_bug4_beitrag_anteilig():
    assert beitrag(Mitglied("Ole", date(1990, 5, 5), date(2026, 7, 1)), 2026) == 3000


# Fehler 5: der Bericht verändert die übergebene Liste nicht
def test_bug5_liste_bleibt_unveraendert():
    mitglieder = [Mitglied("Bernd", date(1980, 3, 3), date(2019, 1, 1)),
                  Mitglied("anna", date(2010, 3, 3), date(2019, 1, 1))]
    vorher = list(mitglieder)
    beitragsliste(mitglieder, 2026)
    assert mitglieder == vorher


# Was schon lief, muss weiter laufen
def test_regression_geld():
    assert parse_euro("12,50") == 1250
    assert parse_euro("-3,05") == -305
    assert parse_euro(" 7 ") == 700
    assert format_euro(-305) == "-3,05 €"
    assert format_euro(5) == "0,05 €"


def test_regression_beitrag():
    assert jahresbeitrag(17) == 3000
    assert jahresbeitrag(64) == 6000
    assert jahresbeitrag(12, 3001) == 1501
    assert anteilige_monate(date(2027, 1, 1), 2026) == 0
    assert alter(date(2000, 6, 15), date(2026, 6, 14)) == 25


def test_regression_bericht():
    mitglieder = [Mitglied("Zoe", date(1950, 1, 2), date(2000, 1, 1)),
                  Mitglied("Max", date(1990, 1, 1), date(2030, 1, 1)),
                  Mitglied("bea", date(1985, 1, 1), date(2000, 1, 1))]
    assert beitragsliste(mitglieder, 2026) == ["bea: 60,00 €", "Zoe: 42,00 €", "Summe: 102,00 €"]
