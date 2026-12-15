"""Leihfristen und Fälligkeit."""
from datetime import date, timedelta

from ausleihe import konfig
from ausleihe.kalender import naechster_oeffnungstag


def leihfrist(art: str) -> int:
    return konfig.LEIHFRIST_TAGE[art]


def faelligkeit(ab: date, art: str) -> date:
    """Fälligkeitsdatum einer Ausleihe oder Verlängerung, die am Tag ab beginnt."""
    return naechster_oeffnungstag(ab + timedelta(days=leihfrist(art)))


def ist_ueberfaellig(faellig: date, stichtag: date) -> bool:
    return stichtag > faellig
