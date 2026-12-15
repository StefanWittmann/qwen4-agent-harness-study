"""Verborgene Abnahme: Buchungen, die ganz in einer anderen liegen, in jeder Lage und durch alle Auswertungen."""
import pytest

from raumplan.belegung import belegt_minuten, freie_zeiten, konflikte, zusammenfassen
from raumplan.bericht import auslastung, naechster_freier_termin, tagesbericht
from raumplan.buchung import Buchung
from raumplan.plan import Plan


def b(von, bis, titel=""):
    return Buchung.aus_text("R", von, bis, titel)


def test_eingeschlossene_buchung_kuerzt_den_block_nicht():
    assert zusammenfassen([b("09:00", "12:00"), b("10:00", "11:00")]) == [(540, 720)]


def test_mehrere_eingeschlossene_buchungen():
    buchungen = [b("08:00", "16:00"), b("09:00", "09:30"), b("10:00", "11:00"), b("15:00", "15:30")]
    assert zusammenfassen(buchungen) == [(480, 960)]
    assert belegt_minuten(buchungen, 480, 1080) == 480
    assert freie_zeiten(buchungen, 480, 1080) == [(960, 1080)]


def test_gleicher_start_verschiedenes_ende():
    assert zusammenfassen([b("09:00", "13:00"), b("09:00", "10:00"), b("09:00", "11:00")]) == [(540, 780)]


def test_eingeschlossen_und_danach_anschliessend():
    buchungen = [b("09:00", "12:00"), b("09:30", "10:00"), b("12:00", "13:00"), b("15:00", "16:00")]
    assert zusammenfassen(buchungen) == [(540, 780), (900, 960)]


def test_luecke_hinter_einer_eingeschlossenen_buchung_ist_nicht_frei():
    buchungen = [b("09:00", "12:00"), b("10:00", "11:00"), b("11:30", "11:45")]
    assert freie_zeiten(buchungen, 540, 780) == [(720, 780)]


@pytest.mark.parametrize("von, bis, minuten", [("09:00", "12:00", 180), ("11:00", "13:00", 60), ("08:00", "09:30", 30)])
def test_belegte_minuten_im_fenster(von, bis, minuten):
    buchungen = [b("09:00", "12:00"), b("10:00", "11:00")]
    assert belegt_minuten(buchungen, Buchung.aus_text("R", von, bis).start, Buchung.aus_text("R", von, bis).ende) == minuten


def test_normale_faelle_bleiben_richtig():
    assert zusammenfassen([b("13:00", "14:00"), b("09:00", "10:00")]) == [(540, 600), (780, 840)]
    assert zusammenfassen([b("09:00", "10:00"), b("10:00", "11:00"), b("10:30", "12:00")]) == [(540, 720)]
    assert zusammenfassen([]) == []


def test_konflikte_unveraendert():
    x, y, z = b("09:00", "12:00", "x"), b("10:00", "11:00", "y"), b("12:00", "13:00", "z")
    assert konflikte([z, y, x]) == [(x, y)]


def test_bericht_mit_anderen_daten():
    plan = Plan()
    plan.buche("Labor", "08:00", "13:00", "Praktikum")
    plan.buche("Labor", "09:00", "10:00", "Sicherheitsunterweisung")
    plan.buche("Labor", "12:00", "12:30", "Aufräumen")
    plan.buche("Büro", "17:00", "18:00")
    assert auslastung(plan) == {"Büro": 10.0, "Labor": 50.0}
    assert tagesbericht(plan) == "Büro: 10.0 % belegt, frei: 08:00-17:00\nLabor: 50.0 % belegt, frei: 13:00-18:00"
    assert naechster_freier_termin(plan, "Labor", 60) == "13:00"
    assert naechster_freier_termin(plan, "Labor", 60, ab="10:00", bis="13:30") is None
