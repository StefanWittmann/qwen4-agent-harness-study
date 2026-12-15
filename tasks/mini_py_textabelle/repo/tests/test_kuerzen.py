from textausgabe import kuerzen


def test_kurz_bleibt():
    assert kuerzen("Ulm", 5) == "Ulm"


def test_lang_wird_gekuerzt():
    assert kuerzen("Donaueschingen", 6) == "Donau…"
