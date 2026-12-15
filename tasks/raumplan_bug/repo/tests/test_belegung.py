from raumplan.belegung import belegt_minuten, freie_zeiten, konflikte, zusammenfassen
from raumplan.buchung import Buchung


def b(von, bis, titel=""):
    return Buchung.aus_text("R", von, bis, titel)


def test_getrennte_buchungen_bleiben_getrennt():
    assert zusammenfassen([b("13:00", "14:00"), b("09:00", "10:00")]) == [(540, 600), (780, 840)]


def test_anschliessende_und_ueberlappende_buchungen_werden_ein_block():
    assert zusammenfassen([b("09:00", "10:00"), b("10:00", "11:00"), b("10:30", "12:00")]) == [(540, 720)]


def test_freie_zeiten_und_belegte_minuten():
    buchungen = [b("09:00", "10:00"), b("13:00", "14:00")]
    assert freie_zeiten(buchungen, 480, 1080) == [(480, 540), (600, 780), (840, 1080)]
    assert belegt_minuten(buchungen, 480, 1080) == 120


def test_konflikte_nur_bei_ueberlappung():
    x, y, z = b("09:00", "10:00", "x"), b("10:00", "11:00", "y"), b("10:30", "12:00", "z")
    assert konflikte([x, y, z]) == [(y, z)]
