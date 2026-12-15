"""Suche in der Kundenliste."""


def suche(kunden, text):
    """Alle Kunden, deren Name text enthält, in der Reihenfolge der Liste.

    Groß- und Kleinschreibung spielen keine Rolle, auch nicht bei Umlauten und ß.
    """
    gesucht = text.casefold()
    return [name for name in kunden if gesucht in name.casefold()]


def anzahl(kunden, text):
    """Wie viele Kunden die Suche findet."""
    return len(suche(kunden, text))
