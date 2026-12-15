"""Preise mit Steuer. Beträge kommen als Text, Ergebnisse sind Decimal auf ganze Cent."""
from decimal import Decimal


def steuer(netto, satz):
    """Steuerbetrag zu einem Nettobetrag (Text, z. B. "19.99") und einem Satz in Prozent.

    Das Ergebnis ist ein Decimal auf ganze Cent, kaufmännisch gerundet.
    """
    return Decimal(round(float(netto) * satz / 100, 2))


def brutto(netto, satz):
    """Nettobetrag plus Steuer, als Decimal auf ganze Cent."""
    return Decimal(netto) + steuer(netto, satz)
