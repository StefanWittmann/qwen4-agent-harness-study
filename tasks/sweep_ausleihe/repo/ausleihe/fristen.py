"""Leihfristen und Fälligkeit."""
from datetime import date, timedelta

from ausleihe import konfig


def leihfrist(art: str) -> int:
    return konfig.LEIHFRIST_TAGE[art]


def faelligkeit(ab: date, art: str) -> date:
    """Fälligkeitsdatum einer Ausleihe oder Verlängerung, die am Tag ab beginnt."""
    ende = ab + timedelta(days=leihfrist(art))
    while ende.weekday() in konfig.SCHLIESS_WOCHENTAGE:
        ende += timedelta(days=1)
    return ende


def ist_ueberfaellig(faellig: date, stichtag: date) -> bool:
    return stichtag > faellig
