from textausgabe import als_tabelle


def test_gleich_breite_letzte_spalte():
    assert als_tabelle([["Name", "Ort"], ["Bea", "Ulm"]]) == "Name | Ort\nBea  | Ulm"


def test_keine_leerzeichen_am_zeilenende():
    text = als_tabelle([["Stadt", "Einwohner"], ["Ulm", "130000"], ["Bad Urach", "12000"]])
    assert text == "Stadt     | Einwohner\nUlm       | 130000\nBad Urach | 12000"


def test_kein_umbruch_am_ende():
    assert not als_tabelle([["a", "b"]]).endswith("\n")
