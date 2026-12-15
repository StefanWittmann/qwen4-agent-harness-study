"""Kommandozeile: python -m lager.cli --datei bestand.json buche A1 5 --typ ein"""
from __future__ import annotations

import argparse

from lager.bestand import Bestand, ZuWenigBestand
from lager.export import journal_csv


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="lager")
    ap.add_argument("--datei", default="bestand.json")
    sub = ap.add_subparsers(dest="kommando", required=True)
    buche = sub.add_parser("buche", help="Ware ein- oder ausbuchen")
    buche.add_argument("artikel")
    buche.add_argument("menge", type=int)
    buche.add_argument("--typ", choices=["ein", "aus"], default="ein")
    sub.add_parser("zeige", help="Bestand anzeigen")
    sub.add_parser("journal", help="Journal als CSV ausgeben")
    args = ap.parse_args(argv)

    bestand = Bestand.lade(args.datei)
    if args.kommando == "buche":
        try:
            if args.typ == "ein":
                bestand.einbuchen(args.artikel, args.menge)
            else:
                bestand.ausbuchen(args.artikel, args.menge)
        except (ZuWenigBestand, ValueError) as fehler:
            print(f"Fehler: {fehler}")
            return 1
        bestand.speichere(args.datei)
        print(f"{args.artikel}: {bestand.menge(args.artikel)}")
    elif args.kommando == "zeige":
        for nr in bestand.artikel():
            print(f"{nr}: {bestand.menge(nr)}")
    else:
        print(journal_csv(bestand), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
