"""Verborgene Abnahme: je Fehler test_bugN_*, je Köder test_koeder_N_* (darf nicht "repariert" werden),
dazu test_regression_* für das, was schon lief."""
from dataclasses import replace
from datetime import date

import pytest

from ausleihe.ausleihen import Ausleihe, AusleiheAbgelehnt, Verwaltung, gesperrt
from ausleihe.bericht import bericht
from ausleihe.csv_io import ausleihen_laden, ausleihen_speichern, mitglieder_laden
from ausleihe.fristen import faelligkeit
from ausleihe.gebuehren import einzelgebuehr, gesamtgebuehr
from ausleihe.geld import format_euro, parse_euro
from ausleihe.kalender import verspaetungstage
from ausleihe.medien import medium
from ausleihe.mitglieder import Mitglied, mitglied
from ausleihe.suche import suche


def bestand():
    return [medium("B-001", "Wölfe im Schnee", "Jakob Grünwald", "buch"),
            medium("B-002", "Die Straße am Fluss", "Marie Strasser", "buch"),
            medium("B-003", "Kochen für Anfänger", "Paul Weißhaupt", "buch"),
            medium("B-004", "Der kleine Drache Funkel", "Lena Grünwald", "buch"),
            medium("D-001", "Reise zum Mond", "", "dvd"),
            medium("S-001", "Burgenbau", "", "spiel")]


def namen(treffer):
    return [m.signatur for m in treffer]


# Fehler 1: Die Leihfrist endet nie an einem Schließtag, auch nicht an Feiertagen (REGELN.md, Leihfristen)
def test_bug1_faelligkeit_ueber_feiertage():
    assert faelligkeit(date(2026, 11, 27), "buch") == date(2026, 12, 29)  # 25.12. Feiertag ... 29.12. Dienstag
    assert faelligkeit(date(2026, 9, 26), "dvd") == date(2026, 10, 6)  # 3.10. Feiertag (Samstag)
    assert faelligkeit(date(2026, 11, 26), "buch") == date(2026, 12, 29)  # 24.12. geschlossen


def test_bug1_verleihen_und_verlaengern():
    v = Verwaltung(bestand(), [mitglied("M-1", "Anna K.")])
    assert v.verleihen("B-001", "M-1", date(2026, 11, 27)).faellig == date(2026, 12, 29)
    v.verleihen("D-001", "M-1", date(2026, 9, 19))
    assert v.verlaengern("D-001", date(2026, 9, 26)).faellig == date(2026, 10, 6)


# Fehler 2: Höchstbetrag 15,00 € je Medium, nicht für die Summe (REGELN.md, Höchstbetrag)
def test_bug2_deckel_je_medium():
    assert einzelgebuehr(19, "dvd") == 1500
    assert einzelgebuehr(15, "dvd") == 1500
    assert gesamtgebuehr([(19, "dvd"), (10, "buch")], "erwachsen") == 1750
    assert gesamtgebuehr([(20, "dvd"), (20, "dvd")], "erwachsen") == 3000


def test_bug2_deckel_bei_kindern():
    assert gesamtgebuehr([(20, "dvd"), (20, "dvd")], "kind") == 1500
    assert gesamtgebuehr([(40, "dvd"), (2, "buch")], "kind") == 770


# Fehler 3: Kontosperre ab 10,00 € (KONTO_SPERRE_AB, nicht GEBUEHR_DECKEL)
def test_bug3_sperre_ab_zehn_euro():
    assert gesperrt(Mitglied("M-9", "Test", "erwachsen", 1000))
    assert gesperrt(Mitglied("M-9", "Test", "erwachsen", 1250))
    assert not gesperrt(Mitglied("M-9", "Test", "erwachsen", 999))


def test_bug3_gesperrtes_konto_leiht_nicht():
    v = Verwaltung(bestand(), [mitglied("M-3", "Petra L.", "", 1250)])
    with pytest.raises(AusleiheAbgelehnt):
        v.verleihen("B-001", "M-3", date(2026, 11, 3))
    assert v.offene() == []


# Fehler 4: Export und Import passen zusammen (README, CSV-Dateien)
def test_bug4_export_import_rundreise(tmp_path):
    ausleihen = [Ausleihe("B-001", "M-1", date(2026, 10, 20), date(2026, 11, 17)),
                 Ausleihe("D-001", "M-2", date(2026, 11, 3), date(2026, 11, 10), date(2026, 11, 12), 1)]
    ausleihen_speichern(ausleihen, tmp_path / "ausleihen.csv")
    assert ausleihen_laden(tmp_path / "ausleihen.csv") == ausleihen


# Fehler 5: Suche unabhängig von Umlautschreibweise und Großschreibung auch in der Anfrage (README, Suche)
def test_bug5_umlaute_in_der_anfrage():
    assert namen(suche(bestand(), "Grünwald")) == ["B-004", "B-001"]
    assert namen(suche(bestand(), "WÖLFE")) == ["B-001"]
    assert namen(suche(bestand(), "Straße")) == ["B-002"]
    assert namen(suche(bestand(), "Anfänger Weißhaupt")) == ["B-003"]


# Fehler 6: Der Mahnbericht verändert die Ausleihen nicht (REGELN.md, Mahnbericht)
def test_bug6_bericht_veraendert_nichts():
    mitglieder = [mitglied("M-1", "Anna K.")]
    ausleihen = [Ausleihe("B-001", "M-1", date(2026, 10, 20), date(2026, 11, 17)),
                 Ausleihe("B-002", "M-1", date(2026, 11, 10), date(2026, 12, 8))]
    vorher = [replace(a) for a in ausleihen]
    zeilen = bericht(bestand(), mitglieder, ausleihen, date(2026, 12, 1))
    assert ausleihen == vorher
    assert "Offene Ausleihen: 2" in zeilen


def test_bug6_bericht_zweimal_gleich():
    mitglieder = [mitglied("M-1", "Anna K.")]
    ausleihen = [Ausleihe("B-001", "M-1", date(2026, 10, 20), date(2026, 11, 17))]
    erster = bericht(bestand(), mitglieder, ausleihen, date(2026, 11, 20))
    zweiter = bericht(bestand(), mitglieder, ausleihen, date(2026, 12, 1))
    assert "  B-001 Wölfe im Schnee: 3 Tage, 0,75 €" in erster
    assert "  B-001 Wölfe im Schnee: 10 Tage, 2,50 €" in zweiter


# Köder 1: Kinder zahlen die Hälfte, auf volle 10 Cent abgerundet (nicht kaufmännisch)
def test_koeder_1_kinder_abrunden():
    assert gesamtgebuehr([(9, "spiel")], "kind") == 220
    assert gesamtgebuehr([(3, "buch")], "kind") == 30
    assert gesamtgebuehr([(19, "buch")], "kind") == 230


# Köder 2: unlesbare Zeilen werden übersprungen, der Rest wird gelesen
def test_koeder_2_kaputte_zeile_wird_uebersprungen(tmp_path):
    datei = tmp_path / "ausleihen.csv"
    datei.write_text("signatur;mitglied;ausgeliehen;faellig;rueckgabe;verlaengerungen\n"
                     "B-001;M-1;2026-10-20;2026-11-17;;0\n"
                     "B-002;M-1;2026-13-01;2026-11-17;;0\n"
                     ";M-1;2026-10-20;2026-11-17;;0\n"
                     "D-001;M-2;2026-11-03;2026-11-10;2026-11-12;1\n", encoding="utf-8")
    assert [a.signatur for a in ausleihen_laden(datei)] == ["B-001", "D-001"]


# Köder 3: Verspätungstage = Öffnungstage nach dem Fälligkeitstag bis einschließlich Rückgabetag
def test_koeder_3_verspaetungstage_grenzen():
    assert verspaetungstage(date(2026, 11, 17), date(2026, 11, 17)) == 0
    assert verspaetungstage(date(2026, 11, 17), date(2026, 11, 19)) == 2
    assert verspaetungstage(date(2026, 11, 28), date(2026, 11, 30)) == 0  # Samstag fällig, Montag Klappe
    assert verspaetungstage(date(2026, 11, 28), date(2026, 12, 1)) == 1


# Köder 4: ein einziger Verspätungstag ist frei, ab zwei Tagen zählt auch der erste
def test_koeder_4_kulanztag():
    assert einzelgebuehr(1, "dvd") == 0
    assert einzelgebuehr(2, "dvd") == 200
    assert einzelgebuehr(3, "buch") == 75
    assert einzelgebuehr(0, "buch") == 0


# Was schon lief, muss weiter laufen
def test_regression_geld_und_suche():
    assert parse_euro("1.234,5") == 123450
    assert parse_euro("12,50 €") == 1250
    assert format_euro(5) == "0,05 €"
    assert suche(bestand(), "") == []
    assert suche(bestand(), "   ") == []
    assert namen(suche(bestand(), "gruenwald")) == ["B-004", "B-001"]
    assert namen(suche(bestand(), "burg", art="spiel")) == ["S-001"]
    assert suche(bestand(), "burg", art="buch") == []


def test_regression_verwaltung():
    v = Verwaltung(bestand(), [mitglied("M-1", "Anna K."), mitglied("M-2", "Jonas B.", "kind")])
    v.verleihen("B-003", "M-1", date(2026, 11, 3))
    with pytest.raises(AusleiheAbgelehnt):
        v.verleihen("B-003", "M-2", date(2026, 11, 3))
    v.verlaengern("B-003", date(2026, 11, 10))
    v.verlaengern("B-003", date(2026, 11, 17))
    with pytest.raises(AusleiheAbgelehnt):
        v.verlaengern("B-003", date(2026, 11, 24))
    _, gebuehr = v.zurueckgeben("B-003", date(2026, 12, 19))  # fällig 15.12., 4 Verspätungstage
    assert gebuehr == 100
    assert v.offene() == []


def test_regression_mitglieder_laden(tmp_path):
    datei = tmp_path / "mitglieder.csv"
    datei.write_text("nummer;name;kategorie;offene_gebuehren\nM-1;Anna K.;;3,00\nM-2;Jonas B.;kind;\n",
                     encoding="utf-8")
    assert mitglieder_laden(datei) == [Mitglied("M-1", "Anna K.", "erwachsen", 300), Mitglied("M-2", "Jonas B.", "kind", 0)]
