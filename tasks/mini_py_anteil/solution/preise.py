"""Preise mit Steuer. Beträge kommen als Text, Ergebnisse sind Decimal auf ganze Cent."""
from decimal import ROUND_HALF_UP, Decimal


def steuer(netto, satz):
    """Steuerbetrag zu einem Nettobetrag (Text, z. B. "19.99") und einem Satz in Prozent.

    Das Ergebnis ist ein Decimal auf ganze Cent, kaufmännisch gerundet.
    """
    return (Decimal(netto) * satz / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def brutto(netto, satz):
    """Nettobetrag plus Steuer, als Decimal auf ganze Cent."""
    return Decimal(netto) + steuer(netto, satz)
