from tabelle import sortiere


def test_aufsteigend_stabil():
    zeilen = [{"id": 1, "punkte": 5}, {"id": 2, "punkte": 3}, {"id": 3, "punkte": 5}]
    assert [z["id"] for z in sortiere(zeilen, "punkte")] == [2, 1, 3]
