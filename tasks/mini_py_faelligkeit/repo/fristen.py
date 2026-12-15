"""Fristen für Rechnungen und Verträge."""
from datetime import timedelta


def zahlungsziel(datum, tage):
    """Datum plus tage Kalendertage."""
    return datum + timedelta(days=tage)


def plus_monate(datum, monate):
    """Derselbe Tag monate Monate später (monate >= 0).

    Gibt es diesen Tag im Zielmonat nicht, gilt der letzte Tag des Zielmonats.
    """
    raise NotImplementedError
