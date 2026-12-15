from tabelle import sortiere

ZEILEN = [{"id": 1, "punkte": 5}, {"id": 2, "punkte": 9}, {"id": 3, "punkte": 5}, {"id": 4, "punkte": 1},
          {"id": 5, "punkte": 9}]


def test_aufsteigend():
    assert [z["id"] for z in sortiere(ZEILEN, "punkte")] == [4, 1, 3, 2, 5]


def test_absteigend_gleiche_werte_in_eingabereihenfolge():
    assert [z["id"] for z in sortiere(ZEILEN, "punkte", absteigend=True)] == [2, 5, 1, 3, 4]


def test_eingabe_bleibt_unveraendert():
    kopie = list(ZEILEN)
    sortiere(ZEILEN, "punkte", absteigend=True)
    assert ZEILEN == kopie
