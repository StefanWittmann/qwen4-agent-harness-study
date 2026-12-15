from kunden import anzahl, suche

KUNDEN = ["Müller GmbH", "Bäckerei Sonne", "Elektro Nord", "Möbel Müllerhaus"]


def test_genaue_schreibweise():
    assert suche(KUNDEN, "Nord") == ["Elektro Nord"]


def test_klein_geschrieben():
    assert suche(KUNDEN, "müller") == ["Müller GmbH", "Möbel Müllerhaus"]


def test_gross_geschrieben():
    assert anzahl(KUNDEN, "BÄCKEREI") == 1
