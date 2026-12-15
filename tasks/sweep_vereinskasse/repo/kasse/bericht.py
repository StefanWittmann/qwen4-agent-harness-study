"""Beitragsliste für den Kassenbericht."""
from kasse.beitrag import beitrag
from kasse.geld import format_euro
from kasse.mitglieder import Mitglied


def beitragsliste(mitglieder: list[Mitglied], jahr: int) -> list[str]:
    """Eine Zeile je Mitglied mit Beitrag > 0, alphabetisch nach Name (Groß- und Kleinschreibung egal),
    am Ende eine Summenzeile. Die übergebene Liste bleibt unverändert."""
    mitglieder.sort(key=lambda m: m.name.lower())
    zeilen, summe = [], 0
    for m in mitglieder:
        b = beitrag(m, jahr)
        if b > 0:
            zeilen.append(f"{m.name}: {format_euro(b)}")
            summe += b
    zeilen.append(f"Summe: {format_euro(summe)}")
    return zeilen
