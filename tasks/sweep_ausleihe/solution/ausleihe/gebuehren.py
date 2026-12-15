"""Säumnisgebühren in Cent."""
from ausleihe import konfig
from ausleihe.kalender import verspaetungstage


def einzelgebuehr(tage: int, art: str) -> int:
    if tage <= konfig.KULANZTAGE:
        return 0
    return min(tage * konfig.GEBUEHR_JE_TAG[art], konfig.GEBUEHR_DECKEL)


def gesamtgebuehr(posten: list[tuple[int, str]], kategorie: str) -> int:
    """posten: (Verspätungstage, Medienart) je Medium eines Mitglieds."""
    summe = sum(einzelgebuehr(tage, art) for tage, art in posten)
    if kategorie == "kind":
        summe = summe // 2 // 10 * 10
    return summe


def posten(ausleihe, art: str) -> tuple[int, str]:
    """(Verspätungstage, Medienart) einer zurückgegebenen Ausleihe."""
    return verspaetungstage(ausleihe.faellig, ausleihe.rueckgabe), art
