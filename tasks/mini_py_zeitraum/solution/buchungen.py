"""Buchungen eines Kontos auswerten. Eine Buchung ist ein Paar (datum, betrag in Cent)."""


def im_zeitraum(buchungen, von, bis):
    """Alle Buchungen vom Tag von bis zum Tag bis, beide Tage gehören dazu. Reihenfolge wie in der Eingabe."""
    return [(datum, betrag) for datum, betrag in buchungen if von <= datum <= bis]


def summe(buchungen, von, bis):
    """Summe der Beträge im Zeitraum, wie bei im_zeitraum."""
    return sum(betrag for _, betrag in im_zeitraum(buchungen, von, bis))
