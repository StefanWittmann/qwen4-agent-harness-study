"""Öffnungstage der Bibliothek."""
from datetime import date, timedelta

from ausleihe import konfig


def ist_oeffnungstag(tag: date) -> bool:
    return (tag.weekday() not in konfig.SCHLIESS_WOCHENTAGE
            and tag not in konfig.FEIERTAGE
            and tag not in konfig.SONDER_SCHLIESSTAGE)


def naechster_oeffnungstag(tag: date) -> date:
    """Der Tag selbst, wenn das Haus geöffnet ist, sonst der nächste Öffnungstag danach."""
    while not ist_oeffnungstag(tag):
        tag += timedelta(days=1)
    return tag


def oeffnungstage(von: date, bis: date) -> list[date]:
    """Alle Öffnungstage von bis bis einschließlich."""
    return [von + timedelta(days=i) for i in range((bis - von).days + 1) if ist_oeffnungstag(von + timedelta(days=i))]


def verspaetungstage(faellig: date, bis: date) -> int:
    return sum(1 for i in range(1, (bis - faellig).days + 1) if ist_oeffnungstag(faellig + timedelta(days=i)))
