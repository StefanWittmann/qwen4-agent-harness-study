from einstellungen import zusammenfuehren


def test_eigener_wert():
    ergebnis = zusammenfuehren({"einheit": "mi"})
    assert ergebnis["einheit"] == "mi"
    assert ergebnis["sprache"] == "de"


def test_leere_werte_zaehlen_nicht():
    ergebnis = zusammenfuehren({"sprache": "", "nachkommastellen": None})
    assert ergebnis["sprache"] == "de"
    assert ergebnis["nachkommastellen"] == 1
