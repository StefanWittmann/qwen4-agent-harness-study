from tabelle import sortiere


def test_absteigend():
    zeilen = [{"id": 1, "punkte": 5}, {"id": 2, "punkte": 9}, {"id": 3, "punkte": 1}]
    assert [z["id"] for z in sortiere(zeilen, "punkte", absteigend=True)] == [2, 1, 3]


def test_standard_bleibt_aufsteigend():
    zeilen = [{"id": 1, "punkte": 5}, {"id": 2, "punkte": 9}]
    assert [z["id"] for z in sortiere(zeilen, "punkte", absteigend=False)] == [1, 2]
