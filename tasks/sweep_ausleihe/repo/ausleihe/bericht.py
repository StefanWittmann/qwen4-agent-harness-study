"""Mahnbericht: überfällige Medien je Mitglied zu einem Stichtag.

Aufruf: python -m ausleihe.bericht <ordner> <stichtag JJJJ-MM-TT>
"""
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from ausleihe import csv_io, konfig
from ausleihe.ausleihen import Ausleihe
from ausleihe.gebuehren import einzelgebuehr, gesamtgebuehr, posten
from ausleihe.geld import format_euro
from ausleihe.medien import Medium
from ausleihe.mitglieder import Mitglied


def _tage(n: int) -> str:
    return "1 Tag" if n == 1 else f"{n} Tage"


def bericht(medien: Sequence[Medium], mitglieder: Sequence[Mitglied], ausleihen: Sequence[Ausleihe],
            stichtag: date) -> list[str]:
    bestand = {m.signatur: m for m in medien}
    zeilen = [f"Mahnbericht zum {stichtag.strftime(konfig.DATUMSFORMAT)}", ""]
    gesamt = ueberfaellig = 0
    for mitglied in sorted(mitglieder, key=lambda m: m.nummer):
        offen = sorted((a for a in ausleihen if a.mitglied == mitglied.nummer and a.rueckgabe is None),
                       key=lambda a: (a.faellig, a.signatur))
        liste = []
        for a in offen:
            a.rueckgabe = stichtag  # bis zum Stichtag rechnen
            tage, art = posten(a, bestand[a.signatur].art)
            if tage > 0:
                liste.append((a, tage, art))
        if not liste:
            continue
        summe = gesamtgebuehr([(tage, art) for _, tage, art in liste], mitglied.kategorie)
        zeilen.append(f"{mitglied.nummer} {mitglied.name} ({mitglied.kategorie})")
        for a, tage, art in liste:
            zeilen.append(f"  {a.signatur} {bestand[a.signatur].titel}: {_tage(tage)}, "
                          f"{format_euro(einzelgebuehr(tage, art))}")
        zeilen += [f"  Summe: {format_euro(summe)}", ""]
        gesamt += summe
        ueberfaellig += len(liste)
    offen_gesamt = sum(1 for a in ausleihen if a.rueckgabe is None)
    zeilen += [f"Überfällige Medien: {ueberfaellig}", f"Offene Ausleihen: {offen_gesamt}",
               f"Gebühren gesamt: {format_euro(gesamt)}"]
    return zeilen


def main(argv: Sequence[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        raise SystemExit("Aufruf: python -m ausleihe.bericht <ordner> <stichtag JJJJ-MM-TT>")
    ordner, stichtag = Path(args[0]), date.fromisoformat(args[1])
    zeilen = bericht(csv_io.medien_laden(ordner / "medien.csv"), csv_io.mitglieder_laden(ordner / "mitglieder.csv"),
                     csv_io.ausleihen_laden(ordner / "ausleihen.csv"), stichtag)
    print("\n".join(zeilen))


if __name__ == "__main__":
    main()
