from datetime import date
from pathlib import Path

from ausleihe.ausleihen import Verwaltung
from ausleihe.csv_io import medien_laden, mitglieder_laden
from ausleihe.fristen import faelligkeit
from ausleihe.gebuehren import einzelgebuehr, gesamtgebuehr
from ausleihe.geld import format_euro, parse_euro
from ausleihe.kalender import ist_oeffnungstag
from ausleihe.medien import medium
from ausleihe.mitglieder import mitglied
from ausleihe.suche import suche

DATEN = Path(__file__).resolve().parent.parent / "daten"


def bestand():
    return [medium("B-1", "Der kleine Drache", "Lena Berg", "buch"),
            medium("B-2", "Kochen für Anfänger", "Paul Stein", "buch"),
            medium("D-1", "Reise zum Mond", "", "dvd")]


def test_geld():
    assert parse_euro("12,50") == 1250
    assert parse_euro("7") == 700
    assert format_euro(123450) == "1.234,50 €"


def test_oeffnungstage():
    assert ist_oeffnungstag(date(2026, 11, 17))  # Dienstag
    assert not ist_oeffnungstag(date(2026, 11, 22))  # Sonntag


def test_faelligkeit_an_einem_oeffnungstag():
    assert faelligkeit(date(2026, 11, 3), "buch") == date(2026, 12, 1)
    assert faelligkeit(date(2026, 11, 19), "dvd") == date(2026, 11, 26)


def test_gebuehren():
    assert einzelgebuehr(5, "buch") == 125
    assert gesamtgebuehr([(5, "buch"), (4, "dvd")], "erwachsen") == 525


def test_suche():
    assert [m.signatur for m in suche(bestand(), "drache")] == ["B-1"]
    assert [m.signatur for m in suche(bestand(), "Reise Mond")] == ["D-1"]


def test_verleihen_verlaengern_zurueckgeben():
    v = Verwaltung(bestand(), [mitglied("M-1", "Anna K.", "erwachsen")])
    a = v.verleihen("B-1", "M-1", date(2026, 11, 3))
    assert a.faellig == date(2026, 12, 1)
    v.verlaengern("B-1", date(2026, 11, 10))
    assert a.faellig == date(2026, 12, 8) and a.verlaengerungen == 1
    zurueck, gebuehr = v.zurueckgeben("B-1", date(2026, 11, 20))
    assert zurueck.rueckgabe == date(2026, 11, 20) and gebuehr == 0
    assert v.offene() == []


def test_beispieldaten_laden():
    assert len(medien_laden(DATEN / "medien.csv")) == 10
    mitglieder = mitglieder_laden(DATEN / "mitglieder.csv")
    assert [m.nummer for m in mitglieder][:2] == ["M-1001", "M-1002"]
    assert mitglieder[1].kategorie == "kind"
