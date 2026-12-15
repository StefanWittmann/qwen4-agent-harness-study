from textausgabe import als_tabelle


def test_zwei_spalten():
    assert als_tabelle([["Name", "Ort"], ["Bea", "Ulm"]]) == "Name | Ort\nBea  | Ulm"


def test_drei_spalten():
    assert als_tabelle([["a", "bb", "x"], ["ccc", "d", "y"]]) == "a   | bb | x\nccc | d  | y"
