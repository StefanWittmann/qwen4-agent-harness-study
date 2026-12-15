"""Mitglieder der Bibliothek."""
from dataclasses import dataclass

from ausleihe import konfig


@dataclass(frozen=True)
class Mitglied:
    nummer: str
    name: str
    kategorie: str = konfig.STANDARD_KATEGORIE
    offene_gebuehren: int = 0  # Cent


def mitglied(nummer: str, name: str, kategorie: str = "", offene_gebuehren: int = 0) -> Mitglied:
    kategorie = kategorie.strip().lower() or konfig.STANDARD_KATEGORIE
    if kategorie not in konfig.HOECHSTZAHL:
        raise ValueError(f"unbekannte Kategorie: {kategorie!r}")
    return Mitglied(nummer.strip(), name.strip(), kategorie, offene_gebuehren)
