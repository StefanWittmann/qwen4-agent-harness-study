"""Fristen für Rechnungen und Verträge."""
import calendar
from datetime import date, timedelta


def zahlungsziel(datum, tage):
    """Datum plus tage Kalendertage."""
    return datum + timedelta(days=tage)


def plus_monate(datum, monate):
    """Derselbe Tag monate Monate später (monate >= 0).

    Gibt es diesen Tag im Zielmonat nicht, gilt der letzte Tag des Zielmonats.
    """
    jahr, monat = divmod(datum.month - 1 + monate, 12)
    jahr += datum.year
    monat += 1
    return date(jahr, monat, min(datum.day, calendar.monthrange(jahr, monat)[1]))
