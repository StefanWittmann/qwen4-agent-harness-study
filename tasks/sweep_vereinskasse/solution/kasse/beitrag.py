"""Jahresbeitrag je Mitglied."""
from datetime import date

from kasse.mitglieder import Mitglied, alter

GRUNDBEITRAG = 6000  # Cent pro Jahr


def jahresbeitrag(alter_jahre: int, grundbeitrag: int = GRUNDBEITRAG) -> int:
    """Beitrag nach Alter am 1. Januar des Beitragsjahres.

    Unter 18: die Hälfte. Ab 65: 30 % Ermäßigung. Sonst der volle Grundbeitrag.
    Ergebnisse werden kaufmännisch auf ganze Cent gerundet (ein halber Cent wird aufgerundet).
    """
    if alter_jahre < 18:
        return round_half_up(grundbeitrag / 2)
    if alter_jahre >= 65:
        return round_half_up(grundbeitrag * 7 / 10)
    return grundbeitrag


def anteilige_monate(eintritt: date, jahr: int) -> int:
    """Monate, für die im Beitragsjahr gezahlt wird. Der Eintrittsmonat zählt voll mit.

    Eintritt vor dem Beitragsjahr: 12. Eintritt im März des Jahres: 10 (März bis Dezember).
    Eintritt nach dem Beitragsjahr: 0.
    """
    if eintritt.year < jahr:
        return 12
    if eintritt.year > jahr:
        return 0
    return 13 - eintritt.month


def beitrag(m: Mitglied, jahr: int, grundbeitrag: int = GRUNDBEITRAG) -> int:
    """Beitrag eines Mitglieds für das Jahr: Jahresbeitrag anteilig nach Monaten, kaufmännisch gerundet."""
    voll = jahresbeitrag(alter(m.geboren, date(jahr, 1, 1)), grundbeitrag)
    return round_half_up(voll * anteilige_monate(m.eintritt, jahr) / 12)


def round_half_up(wert: float) -> int:
    """Kaufmännisch runden: 2,5 -> 3, 2,4 -> 2 (Beträge sind hier nie negativ)."""
    return int(wert + 0.5)
