"""Auswertungen für den Hausmeister: Auslastung, Tagesbericht, nächster freier Termin."""
from __future__ import annotations

from raumplan import zeit
from raumplan.belegung import belegt_minuten, freie_zeiten
from raumplan.plan import Plan

OEFFNUNG = ("08:00", "18:00")


def auslastung(plan: Plan, von: str = OEFFNUNG[0], bis: str = OEFFNUNG[1]) -> dict[str, float]:
    """Je Raum der belegte Anteil des Fensters in Prozent, auf eine Stelle gerundet."""
    a, b = zeit.parse(von), zeit.parse(bis)
    return {raum: round(100 * belegt_minuten(plan.fuer_raum(raum), a, b) / (b - a), 1) for raum in plan.raeume()}


def tagesbericht(plan: Plan, von: str = OEFFNUNG[0], bis: str = OEFFNUNG[1]) -> str:
    """Eine Zeile je Raum: "Raum: 45.0 % belegt, frei: 08:00-09:00, 12:00-18:00" (ohne freie Zeit: "frei: -")."""
    a, b = zeit.parse(von), zeit.parse(bis)
    quoten = auslastung(plan, von, bis)
    zeilen = []
    for raum in plan.raeume():
        frei = ", ".join(f"{zeit.fmt(s)}-{zeit.fmt(e)}" for s, e in freie_zeiten(plan.fuer_raum(raum), a, b))
        zeilen.append(f"{raum}: {quoten[raum]} % belegt, frei: {frei or '-'}")
    return "\n".join(zeilen)


def naechster_freier_termin(plan: Plan, raum: str, dauer: int, ab: str = OEFFNUNG[0], bis: str = OEFFNUNG[1]) -> str | None:
    """Frühester Beginn ab `ab`, zu dem der Raum `dauer` Minuten am Stück frei ist; None, wenn es keinen gibt."""
    luecken = freie_zeiten(plan.fuer_raum(raum), zeit.parse(ab), zeit.parse(bis), mindestens=dauer)
    return zeit.fmt(luecken[0][0]) if luecken else None
