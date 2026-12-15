"""Medien im Bestand."""
from dataclasses import dataclass

from ausleihe import konfig


@dataclass(frozen=True)
class Medium:
    signatur: str
    titel: str
    autor: str
    art: str
    jahr: int | None = None


def medium(signatur: str, titel: str, autor: str, art: str, jahr: int | None = None) -> Medium:
    art = art.strip().lower()
    if art not in konfig.MEDIENARTEN:
        raise ValueError(f"unbekannte Medienart: {art!r}")
    if not signatur.strip() or not titel.strip():
        raise ValueError("Signatur und Titel sind Pflicht")
    return Medium(signatur.strip(), titel.strip(), autor.strip(), art, jahr)
