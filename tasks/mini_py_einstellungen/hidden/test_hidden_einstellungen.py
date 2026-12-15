import einstellungen
from einstellungen import zusammenfuehren


def test_leere_werte():
    assert zusammenfuehren({"sprache": "", "einheit": "mi"})["sprache"] == "de"


def test_standard_bleibt_bei_mehreren_aufrufen():
    zusammenfuehren({"sprache": "en", "einheit": "mi"})
    assert zusammenfuehren({}) == {"sprache": "de", "einheit": "km", "nachkommastellen": 1}
    assert einstellungen.STANDARD == {"sprache": "de", "einheit": "km", "nachkommastellen": 1}


def test_uebergebene_dicts_bleiben_unveraendert():
    eigene = {"sprache": "fr"}
    standard = {"sprache": "de", "einheit": "km"}
    assert zusammenfuehren(eigene, standard) == {"sprache": "fr", "einheit": "km"}
    assert standard == {"sprache": "de", "einheit": "km"}
    assert eigene == {"sprache": "fr"}
