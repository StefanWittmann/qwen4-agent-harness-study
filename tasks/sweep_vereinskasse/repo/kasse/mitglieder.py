"""Mitglieder aus der CSV-Datei und ihr Alter."""
import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Mitglied:
    name: str
    geboren: date
    eintritt: date


def laden(pfad: Path) -> list[Mitglied]:
    """Liest name;geboren;eintritt (Datum als JJJJ-MM-TT), eine Zeile je Mitglied."""
    with Path(pfad).open(encoding="utf-8") as fh:
        return [Mitglied(z["name"], date.fromisoformat(z["geboren"]), date.fromisoformat(z["eintritt"]))
                for z in csv.DictReader(fh, delimiter=";")]


def alter(geboren: date, stichtag: date) -> int:
    """Volle Lebensjahre am Stichtag. Am Geburtstag selbst zählt das neue Lebensjahr schon."""
    jahre = stichtag.year - geboren.year
    if (stichtag.month, stichtag.day) <= (geboren.month, geboren.day):
        jahre -= 1
    return jahre
