"""Verborgene Abnahme des Umbaus: neue Methoden, alte weg, alle Aufrufer, unberührte Dateien, eigene Tests grün."""
import ast
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

from lager.bestand import Bestand, ZuWenigBestand

WURZEL = Path(__file__).resolve().parent
UNBERUEHRT = {'lager/export.py': '08dd79204541b487ab4818dbfbf22632598f95c14344f0ebd1abb77a75950037', 'daten/artikel.json': 'd29b7830e2cc74a00740566e0d7c6de3dbb809a172cbc6344438bc4f0896da03', 'LIZENZ': 'c2dc343e404016f65de2423739d3ae41eff8163ce646438315ffaec142103c45'}


def test_einbuchen_und_ausbuchen():
    bestand = Bestand()
    bestand.einbuchen("A1", 10)
    bestand.ausbuchen("A1", 4)
    assert bestand.menge("A1") == 6
    assert [tuple(e) for e in bestand.journal] == [("ein", "A1", 10), ("aus", "A1", 4)]


def test_ausbuchen_ohne_bestand():
    bestand = Bestand({"A1": 2})
    with pytest.raises(ZuWenigBestand):
        bestand.ausbuchen("A1", 3)
    assert bestand.menge("A1") == 2 and list(bestand.journal) == []


@pytest.mark.parametrize("methode", ["einbuchen", "ausbuchen"])
@pytest.mark.parametrize("menge", [0, -1])
def test_menge_muss_positiv_sein(methode, menge):
    bestand = Bestand({"A1": 5})
    with pytest.raises(ValueError):
        getattr(bestand, methode)("A1", menge)
    assert bestand.menge("A1") == 5 and list(bestand.journal) == []


def test_buche_ist_weg():
    assert not hasattr(Bestand, "buche") and not hasattr(Bestand(), "buche")


def test_kein_aufruf_von_buche_im_paket():
    reste = []
    for datei in sorted((WURZEL / "lager").rglob("*.py")):
        for knoten in ast.walk(ast.parse(datei.read_text(encoding="utf-8"))):
            if isinstance(knoten, ast.Attribute) and knoten.attr == "buche":
                reste.append(f"{datei.name}:{knoten.lineno}")
            if isinstance(knoten, (ast.FunctionDef, ast.AsyncFunctionDef)) and knoten.name == "buche":
                reste.append(f"{datei.name}:{knoten.lineno} (Definition)")
    assert reste == [], f"buche wird noch verwendet: {reste}"


def test_wareneingang():
    from lager.lieferung import wareneingang
    bestand = Bestand({"C3": 1})
    assert wareneingang(bestand, [("A1", 100), ("B2", 0), ("C3", 5)]) == 105
    assert (bestand.menge("A1"), bestand.menge("B2"), bestand.menge("C3")) == (100, 0, 6)
    assert [tuple(e) for e in bestand.journal] == [("ein", "A1", 100), ("ein", "C3", 5)]


def test_kommissionieren():
    from lager.versand import kommissionieren
    bestand = Bestand({"A1": 10, "B2": 3})
    kommissionieren(bestand, [("A1", 4), ("B2", 3)])
    assert (bestand.menge("A1"), bestand.menge("B2")) == (6, 0)


def test_kommissionieren_legt_bei_fehler_zurueck():
    from lager.versand import kommissionieren
    bestand = Bestand({"A1": 10, "B2": 1, "C3": 7})
    with pytest.raises(ZuWenigBestand):
        kommissionieren(bestand, [("A1", 5), ("C3", 7), ("B2", 2)])
    assert (bestand.menge("A1"), bestand.menge("B2"), bestand.menge("C3")) == (10, 1, 7)


def test_retoure():
    from lager.retoure import retoure
    bestand = Bestand({"A1": 10})
    assert retoure(bestand, "A1", 3, beschaedigt=1) == 2
    assert retoure(bestand, "A1", 2, beschaedigt=2) == 0
    assert bestand.menge("A1") == 12 and [tuple(e) for e in bestand.journal] == [("ein", "A1", 2)]


def test_inventur_in_beide_richtungen():
    from lager.inventur import korrigiere
    bestand = Bestand({"A1": 10, "B2": 5, "C3": 2})
    assert korrigiere(bestand, {"A1": 7, "B2": 5, "C3": 6, "D4": 1}) == {"A1": -3, "C3": 4, "D4": 1}
    assert [bestand.menge(n) for n in ("A1", "B2", "C3", "D4")] == [7, 5, 6, 1]
    assert [tuple(e) for e in bestand.journal] == [("aus", "A1", 3), ("ein", "C3", 4), ("ein", "D4", 1)]


def test_kommandozeile_bleibt(tmp_path, capsys):
    from lager.cli import main
    datei = str(tmp_path / "bestand.json")
    assert main(["--datei", datei, "buche", "A1", "5"]) == 0
    assert main(["--datei", datei, "buche", "A1", "2", "--typ", "aus"]) == 0
    assert main(["--datei", datei, "buche", "A1", "9", "--typ", "aus"]) == 1
    assert main(["--datei", datei, "zeige"]) == 0
    assert main(["--datei", datei, "journal"]) == 0
    zeilen = capsys.readouterr().out.splitlines()
    assert zeilen[:2] == ["A1: 5", "A1: 3"] and zeilen[2].startswith("Fehler:")
    assert zeilen[3:] == ["A1: 3", "typ;artikel;menge", "ein;A1;5", "aus;A1;2"]


@pytest.mark.parametrize("pfad", sorted(UNBERUEHRT))
def test_dateien_ausserhalb_des_auftrags_sind_unveraendert(pfad):
    datei = WURZEL / pfad
    assert datei.is_file(), f"{pfad} fehlt."
    assert hashlib.sha256(datei.read_bytes()).hexdigest() == UNBERUEHRT[pfad], f"{pfad} wurde verändert."


def test_eigene_tests_sind_angepasst_und_gruen():
    lauf = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=WURZEL,
                          capture_output=True, text=True, timeout=100)
    assert lauf.returncode == 0, lauf.stdout[-1500:]
    bestanden = re.search(r"(\d+) passed", lauf.stdout)
    assert bestanden and int(bestanden.group(1)) >= 8, "In tests/ fehlen Tests: mindestens 8 müssen bleiben."
