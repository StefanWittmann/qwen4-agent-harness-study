"""Verborgene Abnahme der Tabellenkalkulation: 20 Tests, je einer pro Punkt der Spezifikation.

Jeder Test lädt tabelle.py selbst. So zählt auch ein Zwischenstand, in dem erst ein Teil fertig ist.
"""
import subprocess
import sys
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parent


def neu(**zellen):
    from tabelle import Tabelle
    t = Tabelle()
    for name, inhalt in zellen.items():
        t.setze(name, inhalt)
    return t


def test_01_zahlen_und_text():
    t = neu(A1=3, A2=2.5, A3="12", A4="2,5", A5=" -3 ", A6="Hallo", A7="2.5", A8="12 Stück")
    assert [t.wert(f"A{i}") for i in range(1, 9)] == [3.0, 2.5, 12.0, 2.5, -3.0, "Hallo", 2.5, "12 Stück"]
    assert all(isinstance(t.wert(f"A{i}"), float) for i in (1, 2, 3, 4, 5, 7))


def test_02_leere_zellen_und_leeren():
    t = neu(B2=5)
    assert t.wert("A1") is None and t.wert("z99") is None
    t.setze("B2", "")
    assert t.wert("B2") is None
    t.setze("B2", "   ")
    assert t.wert("B2") is None and t.formel("B2") is None


@pytest.mark.parametrize("name", ["A0", "AA1", "1A", "A100", "", "A", "Ä1", "A1:B2"])
def test_03_ungueltige_zellnamen(name):
    t = neu()
    for aufruf in (lambda: t.setze(name, 1), lambda: t.wert(name), lambda: t.anzeige(name), lambda: t.formel(name)):
        with pytest.raises(ValueError):
            aufruf()


def test_04_grundrechenarten_und_vorrang():
    t = neu(A1="=1+2*3", A2="=(1+2)*3", A3="=10/4", A4="= 2 - 3 - 4 ", A5="=2*-3", A6="=-(2+3)*2", A7="=2,5*2", A8="=1.5+1",
            A9="=8/4/2", B1="=+3")
    assert [t.wert(f"A{i}") for i in range(1, 10)] == [7.0, 9.0, 2.5, -5.0, -6.0, -10.0, 5.0, 2.5, 1.0]
    assert t.wert("B1") == 3.0 and t.formel("a1") == "=1+2*3" and t.formel("B2") is None


def test_05_zellbezuege_und_neuberechnung():
    t = neu(A1=2, B1=3, C1="=a1+B1", D1="=C1*2", E1="=Z9+1")
    assert (t.wert("C1"), t.wert("d1"), t.wert("E1")) == (5.0, 10.0, 1.0)
    t.setze("A1", 10)
    assert (t.wert("C1"), t.wert("D1")) == (13.0, 26.0)
    t.setze("C1", 1)
    assert t.wert("D1") == 2.0 and t.formel("C1") is None


def test_06_summe():
    t = neu(A1=1, A2=2, A3=3, B1=10, C1="=SUMME(A1:A3)", C2="=summe(A1:A3; B1; 5)", C3="=SUMME(A1;A2)*2", C4="=Summe(D1:D5)")
    assert [t.wert(f"C{i}") for i in range(1, 5)] == [6.0, 21.0, 6.0, 0.0]


def test_07_mittel_min_max_anzahl_ueberspringen_text_und_leere():
    t = neu(A1=4, A2="Text", A4=8, A5="=1=1", B1="=MITTEL(A1:A5)", B2="=MIN(A1:A5)", B3="=MAX(A1:A5)", B4="=ANZAHL(A1:A5)",
            B5="=MAX(C1:C3)", B6="=ANZAHL(C1:C3)", B7="=MIN(A1:A5;-2)")
    assert [t.wert(f"B{i}") for i in range(1, 8)] == [6.0, 4.0, 8.0, 2.0, 0.0, 0.0, -2.0]


def test_08_bereiche_als_rechteck_in_jeder_richtung():
    t = neu(A1=1, B1=2, A2=3, B2=4, C3=100, D1="=SUMME(A1:B2)", D2="=SUMME(B2:A1)", D3="=SUMME(B1:A2)", D4="=ANZAHL(a1:c3)")
    assert [t.wert(f"D{i}") for i in range(1, 5)] == [10.0, 10.0, 10.0, 5.0]


def test_09_vergleiche_und_wahrheitswerte():
    t = neu(A1=5, B1="=A1>3", B2="=A1<=4", B3="=A1=5", B4="=A1<>5", B5="=1+1=2", B6="=WAHR", B7="=FALSCH", B8='="a"="a"',
            B9="=A1>=5")
    werte = [t.wert(f"B{i}") for i in range(1, 10)]
    assert werte == [True, False, True, False, True, True, False, True, True]
    assert all(isinstance(w, bool) for w in werte)


def test_10_wenn():
    t = neu(A1=0, B1='=WENN(A1=0; "leer"; 1/A1)', B2="=WENN(A1; 1; 2)", B3="=wenn(A1<1; WENN(A1<0; -1; 0); 1)+10",
            B4="=WENN(WAHR; 7; FOO(1))")
    assert [t.wert(f"B{i}") for i in range(1, 5)] == ["leer", 2.0, 10.0, 7.0]
    t.setze("A1", 4)
    assert [t.wert(f"B{i}") for i in range(1, 4)] == [0.25, 1.0, 11.0]


def test_11_runden():
    t = neu(A1="=RUNDEN(2,5; 0)", A2="=RUNDEN(3,5; 0)", A3="=RUNDEN(-2,5; 0)", A4="=RUNDEN(1,005; 2)", A5="=RUNDEN(1250; -2)",
            A6="=runden(2,675; 2)", A7="=RUNDEN(10/3; 3)")
    assert [t.wert(f"A{i}") for i in range(1, 8)] == [3.0, 4.0, -3.0, 1.01, 1300.0, 2.68, 3.333]


def test_12_text_und_verkettung():
    t = neu(A1=5, A2=2.5, A3="Welt", B1='="Summe: "&A1', B2='="Hallo "&A3&"!"', B3="=A1&A2", B4='=A9&"x"', B5='="a"&1+2',
            B6='=(A1>3)&""', B7='="a;b"')
    assert [t.wert(f"B{i}") for i in range(1, 8)] == ["Summe: 5", "Hallo Welt!", "52,5", "x", "a3", "WAHR", "a;b"]


def test_13_division_durch_null():
    t = neu(A1=0, B1="=1/0", B2="=5/A1", B3="=MITTEL(C1:C9)", B4="=1/(2-2)", B5="=MITTEL(A1)")
    assert [t.wert(f"B{i}") for i in range(1, 6)] == ["#DIV/0!", "#DIV/0!", "#DIV/0!", "#DIV/0!", 0.0]


def test_14_wert_fehler_und_leere_zelle_als_null():
    t = neu(A1="Text", B1="=A1+1", B2="=A1*2", B3="=-A1", B4='="a"+1', B5="=C9+1", B6="=C9*5", B7="=SUMME(A1;1)")
    assert [t.wert(f"B{i}") for i in range(1, 8)] == ["#WERT!", "#WERT!", "#WERT!", "#WERT!", 1.0, 0.0, "#WERT!"]


def test_15_name_und_syntaxfehler():
    t = neu(A1="=FOO(1)", A2="=ABC", A3="=1+", A4="=(1", A5="=1 2", A6="=", A7="=SUMME(1;", A8="=2*)", A9="=1+#")
    assert [t.wert(f"A{i}") for i in range(1, 10)] == ["#NAME?", "#NAME?"] + ["#SYNTAX!"] * 7
    assert t.formel("A3") == "=1+"


def test_16_zyklen():
    t = neu(A1="=B1+1", B1="=C1", C1="=A1", D1="=A1*2", E1="=E1", F1=1, G1="=F1+1")
    assert [t.wert(f"{s}1") for s in "ABCDE"] == ["#ZYKLUS!"] * 5
    assert t.wert("G1") == 2.0
    t.setze("C1", 5)
    assert [t.wert(f"{s}1") for s in "ABCD"] == [6.0, 5.0, 5.0, 12.0]


def test_17_fehler_pflanzen_sich_fort():
    t = neu(A1="=1/0", A2=3, B1="=A1+1", B2="=SUMME(A1:A2)", B3='=A1&"x"', B4="=A1=1", B5="=WENN(A2>1; 9; A1)",
            B6="=WENN(A1; 1; 2)", B7="=MAX(A2; B1)", B8="=RUNDEN(FOO(1); 1)")
    assert [t.wert(f"B{i}") for i in range(1, 9)] == ["#DIV/0!"] * 4 + [9.0, "#DIV/0!", "#DIV/0!", "#NAME?"]


def test_18_anzeige():
    t = neu(A1=42, A2=-7, A3=3.14159, A4=2.5, A5=0.125, A6="Text", A7="=1=1", A8="=1/0", A9=-0.001, B1=1234.5, B2="=2<1",
            B3=1.005, B4=1000000)
    assert [t.anzeige(f"A{i}") for i in range(1, 10)] == ["42", "-7", "3,14", "2,5", "0,13", "Text", "WAHR", "#DIV/0!", "0"]
    assert [t.anzeige(z) for z in ("B1", "B2", "B3", "B4", "C1")] == ["1234,5", "FALSCH", "1,01", "1000000", ""]


def test_19_csv_schreiben_und_laden():
    from tabelle import Tabelle
    t = neu(A1="Posten", B1="Preis", A2="Kabel; 2 m", B2=2.5, A3='Schild "Achtung"', B3=0.125, A5="Summe", B5="=SUMME(B2:B4)", C5="=B5>2")
    assert t.als_csv() == 'Posten;Preis;\n"Kabel; 2 m";2,5;\n"Schild ""Achtung""";0,13;\n;;\nSumme;2,63;WAHR'
    roh = t.als_csv(formeln=True)
    assert roh == 'Posten;Preis;\n"Kabel; 2 m";2,5;\n"Schild ""Achtung""";0,125;\n;;\nSumme;=SUMME(B2:B4);=B5>2'
    kopie = Tabelle.lade_csv(roh)
    assert kopie.wert("B5") == 2.625 and kopie.wert("A2") == "Kabel; 2 m" and kopie.formel("C5") == "=B5>2"
    assert kopie.als_csv() == t.als_csv() and Tabelle().als_csv() == ""
    assert Tabelle.lade_csv("1;2\n=A1+B1").wert("A2") == 3.0
    with pytest.raises(ValueError):
        Tabelle.lade_csv(";".join(["1"] * 27))
    with pytest.raises(ValueError):
        Tabelle.lade_csv("\n".join(["1"] * 100))


def test_20_kommandozeile(tmp_path):
    datei = tmp_path / "plan.csv"
    datei.write_text("Menge;Preis;Summe\n3;2,5;=A2*B2\n2;0,99;=A3*B3\n;;=SUMME(C2:C3)", encoding="utf-8")

    def lauf(*args):
        return subprocess.run([sys.executable, str(WURZEL / "tabelle.py"), *args], capture_output=True, text=True, timeout=30)

    alles = lauf(str(datei))
    assert alles.returncode == 0 and alles.stdout.strip() == "Menge;Preis;Summe\n3;2,5;7,5\n2;0,99;1,98\n;;9,48"
    zellen = lauf(str(datei), "C4", "a1", "B9")
    assert zellen.returncode == 0 and zellen.stdout.splitlines() == ["9,48", "Menge", ""]
    fehlt = lauf(str(tmp_path / "gibtsnicht.csv"))
    assert fehlt.returncode == 1 and fehlt.stderr.strip() != ""
