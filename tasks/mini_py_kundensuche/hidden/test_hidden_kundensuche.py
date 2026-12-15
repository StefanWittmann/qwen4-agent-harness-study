from kunden import anzahl, suche

KUNDEN = ["Müller GmbH", "Bäckerei Sonne", "Großhandel Süd", "Hauptstrasse 5 Kiosk", "Elektro Nord"]


def test_umlaute():
    assert suche(KUNDEN, "MÜLLER") == ["Müller GmbH"]
    assert anzahl(KUNDEN, "bäckerei") == 1


def test_scharfes_s_gross_geschrieben():
    assert suche(KUNDEN, "GROSSHANDEL") == ["Großhandel Süd"]


def test_scharfes_s_in_der_suche():
    assert suche(KUNDEN, "straße") == ["Hauptstrasse 5 Kiosk"]
