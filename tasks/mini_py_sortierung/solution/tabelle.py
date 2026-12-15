"""Zeilen einer Tabelle (Liste von Dicts) sortieren."""


def sortiere(zeilen, spalte, absteigend=False):
    """Sortiert nach spalte und gibt eine neue Liste zurück, aufsteigend oder mit absteigend=True absteigend.

    Zeilen mit gleichem Wert behalten immer ihre Reihenfolge aus der Eingabe.
    """
    return sorted(zeilen, key=lambda zeile: zeile[spalte], reverse=absteigend)
