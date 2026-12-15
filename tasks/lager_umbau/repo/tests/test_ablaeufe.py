import pytest

from lager.bestand import Bestand, ZuWenigBestand
from lager.cli import main
from lager.export import journal_csv
from lager.inventur import korrigiere
from lager.lieferung import wareneingang
from lager.retoure import retoure
from lager.versand import kommissionieren


def test_wareneingang():
    bestand = Bestand()
    assert wareneingang(bestand, [("A1", 100), ("B2", 0), ("C3", 5)]) == 105
    assert bestand.menge("A1") == 100 and bestand.menge("B2") == 0


def test_kommissionieren_ganz_oder_gar_nicht():
    bestand = Bestand({"A1": 10, "B2": 1})
    with pytest.raises(ZuWenigBestand):
        kommissionieren(bestand, [("A1", 5), ("B2", 2)])
    assert bestand.menge("A1") == 10 and bestand.menge("B2") == 1


def test_retoure_und_inventur():
    bestand = Bestand({"A1": 10})
    assert retoure(bestand, "A1", 3, beschaedigt=1) == 2
    assert korrigiere(bestand, {"A1": 9, "C3": 4}) == {"A1": -3, "C3": 4}
    assert journal_csv(bestand).splitlines()[-1] == "ein;C3;4"


def test_kommandozeile(tmp_path, capsys):
    datei = str(tmp_path / "bestand.json")
    assert main(["--datei", datei, "buche", "A1", "5"]) == 0
    assert main(["--datei", datei, "buche", "A1", "2", "--typ", "aus"]) == 0
    assert capsys.readouterr().out.splitlines() == ["A1: 5", "A1: 3"]
