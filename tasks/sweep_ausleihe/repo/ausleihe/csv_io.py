"""Ein- und Ausgabe der CSV-Dateien."""
import csv
from collections.abc import Callable, Iterable
from datetime import date
from pathlib import Path
from typing import TypeVar

from ausleihe import konfig
from ausleihe.ausleihen import Ausleihe
from ausleihe.geld import parse_euro
from ausleihe.medien import Medium, medium
from ausleihe.mitglieder import Mitglied, mitglied

T = TypeVar("T")

AUSLEIHE_FELDER = ["signatur", "mitglied", "ausgeliehen", "faellig", "rueckgabe", "verlaengerungen"]


def _feld(zeile: dict, name: str, pflicht: bool = True) -> str:
    wert = (zeile.get(name) or "").strip()
    if pflicht and not wert:
        raise ValueError(f"Feld {name} fehlt")
    return wert


def _lesen(pfad: Path, umwandeln: Callable[[dict], T | None]) -> list[T]:
    with Path(pfad).open(encoding="utf-8", newline="") as fh:
        zeilen = [umwandeln(z) for z in csv.DictReader(fh, delimiter=";")]
    return [z for z in zeilen if z is not None]


def _medium(z: dict) -> Medium | None:
    try:
        jahr = _feld(z, "jahr", pflicht=False)
        return medium(_feld(z, "signatur"), _feld(z, "titel"), _feld(z, "autor", pflicht=False),
                      _feld(z, "art"), int(jahr) if jahr else None)
    except ValueError:
        return None


def _mitglied(z: dict) -> Mitglied | None:
    try:
        offen = _feld(z, "offene_gebuehren", pflicht=False)
        return mitglied(_feld(z, "nummer"), _feld(z, "name"), _feld(z, "kategorie", pflicht=False),
                        parse_euro(offen) if offen else 0)
    except ValueError:
        return None


def _ausleihe(z: dict) -> Ausleihe | None:
    try:
        rueckgabe = _feld(z, "rueckgabe", pflicht=False)
        return Ausleihe(signatur=_feld(z, "signatur"), mitglied=_feld(z, "mitglied"),
                        ausgeliehen=date.fromisoformat(_feld(z, "ausgeliehen")),
                        faellig=date.fromisoformat(_feld(z, "faellig")),
                        rueckgabe=date.fromisoformat(rueckgabe) if rueckgabe else None,
                        verlaengerungen=int(_feld(z, "verlaengerungen", pflicht=False) or 0))
    except ValueError:
        return None


def medien_laden(pfad: Path) -> list[Medium]:
    return _lesen(pfad, _medium)


def mitglieder_laden(pfad: Path) -> list[Mitglied]:
    return _lesen(pfad, _mitglied)


def ausleihen_laden(pfad: Path) -> list[Ausleihe]:
    return _lesen(pfad, _ausleihe)


def _datum_text(tag: date | None) -> str:
    return tag.strftime(konfig.DATUMSFORMAT) if tag else ""


def ausleihen_speichern(ausleihen: Iterable[Ausleihe], pfad: Path) -> None:
    with Path(pfad).open("w", encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(AUSLEIHE_FELDER)
        for a in ausleihen:
            schreiber.writerow([a.signatur, a.mitglied, _datum_text(a.ausgeliehen), _datum_text(a.faellig),
                                _datum_text(a.rueckgabe), a.verlaengerungen])
