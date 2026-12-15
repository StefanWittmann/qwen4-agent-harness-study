from noten import schnitt, zeugnis


def test_ganzer_schnitt():
    assert schnitt([2, 2, 2]) == 2


def test_halber_schnitt():
    assert schnitt([1, 2]) == 1.5


def test_zeugnis():
    assert zeugnis({"A": [2, 3, 3], "B": [1]}) == {"A": 2.7, "B": 1}
