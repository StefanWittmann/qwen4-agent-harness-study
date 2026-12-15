import pytest

from lager.bestand import Bestand, ZuWenigBestand


def test_ein_und_ausbuchen():
    bestand = Bestand()
    bestand.einbuchen("A1", 10)
    bestand.ausbuchen("A1", 4)
    assert bestand.menge("A1") == 6
    assert bestand.journal == [("ein", "A1", 10), ("aus", "A1", 4)]


def test_zu_wenig_bestand():
    bestand = Bestand({"A1": 2})
    with pytest.raises(ZuWenigBestand):
        bestand.ausbuchen("A1", 3)
    assert bestand.menge("A1") == 2 and bestand.journal == []


def test_menge_muss_positiv_sein():
    with pytest.raises(ValueError):
        Bestand().einbuchen("A1", 0)


def test_speichern_und_laden(tmp_path):
    bestand = Bestand()
    bestand.einbuchen("B2", 7)
    bestand.speichere(tmp_path / "b.json")
    geladen = Bestand.lade(tmp_path / "b.json")
    assert geladen.menge("B2") == 7 and geladen.journal == [("ein", "B2", 7)]
