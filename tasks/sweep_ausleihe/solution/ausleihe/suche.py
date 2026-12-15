"""Suche im Bestand nach Titel und Autor."""
from collections.abc import Iterable

from ausleihe.medien import Medium

UMSCHRIFT = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def normalisieren(text: str) -> str:
    return text.lower().translate(UMSCHRIFT)


def _suchtext(m: Medium) -> str:
    return normalisieren(f"{m.titel} {m.autor}")


def suche(bestand: Iterable[Medium], anfrage: str, art: str | None = None) -> list[Medium]:
    woerter = normalisieren(anfrage).split()
    if not woerter:
        return []
    treffer = [m for m in bestand
               if (art is None or m.art == art) and all(w in _suchtext(m) for w in woerter)]
    return sorted(treffer, key=lambda m: (normalisieren(m.titel), m.signatur))
