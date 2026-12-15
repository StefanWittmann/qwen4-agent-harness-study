from pathlib import Path

from raumplan.bericht import auslastung, naechster_freier_termin, tagesbericht
from raumplan.plan import Plan

DATEN = Path(__file__).resolve().parent.parent / "daten" / "buchungen.json"


def test_auslastung_des_tages():
    # Atelier: 09-12 und 14-15:30 = 270 von 600 Minuten; Saal: 08-12:30 und 16-18 = 390; Werkstatt: 240
    assert auslastung(Plan.aus_datei(DATEN)) == {"Atelier": 45.0, "Saal": 65.0, "Werkstatt": 40.0}


def test_tagesbericht_saal():
    zeilen = tagesbericht(Plan.aus_datei(DATEN)).splitlines()
    assert zeilen[1] == "Saal: 65.0 % belegt, frei: 12:30-16:00"


def test_naechster_freier_termin_im_saal():
    plan = Plan.aus_datei(DATEN)
    assert naechster_freier_termin(plan, "Saal", 120) == "12:30"
    assert naechster_freier_termin(plan, "Saal", 240) is None
