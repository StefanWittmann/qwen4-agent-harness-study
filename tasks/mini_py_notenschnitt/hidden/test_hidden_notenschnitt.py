from noten import schnitt, zeugnis


def test_schnitte():
    assert schnitt([1, 2]) == 1.5
    assert schnitt([2, 3, 3]) == 2.7
    assert schnitt([4]) == 4


def test_ohne_noten():
    assert schnitt([]) is None


def test_zeugnis_mit_leerer_liste():
    assert zeugnis({"A": [1, 2], "B": []}) == {"A": 1.5, "B": None}
