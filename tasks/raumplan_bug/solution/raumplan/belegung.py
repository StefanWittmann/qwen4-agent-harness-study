"""Rechnen mit den Buchungen eines Raums: Blöcke, freie Zeiten, Konflikte."""
from __future__ import annotations

from collections.abc import Iterable

from raumplan.buchung import Buchung


def zusammenfassen(buchungen: Iterable[Buchung]) -> list[tuple[int, int]]:
    """Fasst Buchungen zu lückenlosen Blöcken (start, ende) zusammen, nach Start sortiert.

    Buchungen, die sich überlappen oder direkt aneinander anschließen, ergeben einen Block. Ein Block reicht
    vom frühesten Start bis zum spätesten Ende seiner Buchungen.
    """
    bloecke: list[tuple[int, int]] = []
    for b in sorted(buchungen):
        if bloecke and b.start <= bloecke[-1][1]:
            bloecke[-1] = (bloecke[-1][0], max(bloecke[-1][1], b.ende))
        else:
            bloecke.append((b.start, b.ende))
    return bloecke


def belegt_minuten(buchungen: Iterable[Buchung], von: int, bis: int) -> int:
    """Belegte Minuten im Fenster von-bis. Doppelt belegte Zeit zählt einmal."""
    return sum(max(0, min(ende, bis) - max(start, von)) for start, ende in zusammenfassen(buchungen))


def freie_zeiten(buchungen: Iterable[Buchung], von: int, bis: int, mindestens: int = 1) -> list[tuple[int, int]]:
    """Lücken im Fenster von-bis, die mindestens `mindestens` Minuten lang sind."""
    frei, zeiger = [], von
    for start, ende in zusammenfassen(buchungen):
        if start >= bis:
            break
        if start - zeiger >= mindestens:
            frei.append((zeiger, start))
        zeiger = max(zeiger, ende)
    if bis - zeiger >= mindestens:
        frei.append((zeiger, bis))
    return frei


def konflikte(buchungen: Iterable[Buchung]) -> list[tuple[Buchung, Buchung]]:
    """Paare von Buchungen, die sich überlappen. Direkt aneinander anschließende Buchungen sind kein Konflikt."""
    geordnet = sorted(buchungen)
    return [(a, b) for i, a in enumerate(geordnet) for b in geordnet[i + 1:] if b.start < a.ende]
