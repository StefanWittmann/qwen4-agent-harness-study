"""Kleine Tabellenkalkulation nach SPEC.md."""
from __future__ import annotations

import csv
import io
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ZELLE = re.compile(r"^([A-Za-z])([1-9]\d?)$")
ZAHL = re.compile(r"^[+-]?\d+(?:[.,]\d+)?$")
TOKEN = re.compile(r'\s*(?:(\d+(?:[.,]\d+)?)|"([^"]*)"|([A-Za-zÄÖÜäöü]+\d*)|(<=|>=|<>|[-+*/&()=<>;:]))')


class Fehler(Exception):
    def __init__(self, code: str) -> None:
        self.code = code


def zellname(name: object) -> str:
    if not isinstance(name, str) or not ZELLE.match(name):
        raise ValueError(f"ungültiger Zellname: {name!r}")
    return name.upper()


def runde(x: float, stellen: int) -> float:
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-stellen), rounding=ROUND_HALF_UP))


def zeige(wert: object) -> str:
    if wert is None:
        return ""
    if isinstance(wert, bool):
        return "WAHR" if wert else "FALSCH"
    if isinstance(wert, float):
        if wert == int(wert):
            return str(int(wert))
        text = f"{runde(wert, 2):.2f}".rstrip("0").rstrip(".").replace(".", ",")
        return "0" if text in ("-0", "") else text
    return str(wert)


class Leser:
    """Zerlegt eine Formel und baut einen Baum aus Tupeln."""

    def __init__(self, text: str) -> None:
        self.tokens: list[tuple[str, object]] = []
        pos, text = 0, text.rstrip()
        while pos < len(text):
            m = TOKEN.match(text, pos)
            if not m:
                raise Fehler("#SYNTAX!")
            zahl, wort, name, op = m.groups()
            if zahl is not None:
                self.tokens.append(("zahl", float(zahl.replace(",", "."))))
            elif wort is not None:
                self.tokens.append(("text", wort))
            elif name is not None:
                self.tokens.append(("name", name.upper()))
            else:
                self.tokens.append(("op", op))
            pos = m.end()
        self.i = 0

    def blick(self) -> tuple[str, object]:
        return self.tokens[self.i] if self.i < len(self.tokens) else ("ende", None)

    def nimm(self, op: str) -> bool:
        if self.blick() == ("op", op):
            self.i += 1
            return True
        return False

    def formel(self) -> tuple:
        baum = self.vergleich()
        if self.blick()[0] != "ende":
            raise Fehler("#SYNTAX!")
        return baum

    def vergleich(self) -> tuple:
        links = self.kette()
        art, op = self.blick()
        if art == "op" and op in ("=", "<>", "<", ">", "<=", ">="):
            self.i += 1
            return ("vgl", op, links, self.kette())
        return links

    def kette(self) -> tuple:
        links = self.summe()
        while self.nimm("&"):
            links = ("kette", links, self.summe())
        return links

    def summe(self) -> tuple:
        links = self.produkt()
        while self.blick() in (("op", "+"), ("op", "-")):
            op = self.blick()[1]
            self.i += 1
            links = ("rechne", op, links, self.produkt())
        return links

    def produkt(self) -> tuple:
        links = self.vorzeichen()
        while self.blick() in (("op", "*"), ("op", "/")):
            op = self.blick()[1]
            self.i += 1
            links = ("rechne", op, links, self.vorzeichen())
        return links

    def vorzeichen(self) -> tuple:
        if self.nimm("-"):
            return ("minus", self.vorzeichen())
        if self.nimm("+"):
            return ("plus", self.vorzeichen())
        return self.kern()

    def kern(self) -> tuple:
        art, wert = self.blick()
        self.i += 1
        if art in ("zahl", "text"):
            return ("wert", wert)
        if art == "name":
            if self.nimm("("):
                args = []
                if not self.nimm(")"):
                    while True:
                        args.append(self.argument())
                        if self.nimm(")"):
                            break
                        if not self.nimm(";"):
                            raise Fehler("#SYNTAX!")
                return ("funktion", wert, args)
            if wert in ("WAHR", "FALSCH"):
                return ("wert", wert == "WAHR")
            if ZELLE.match(wert):
                return ("zelle", wert)
            return ("name", wert)
        if (art, wert) == ("op", "("):
            baum = self.vergleich()
            if not self.nimm(")"):
                raise Fehler("#SYNTAX!")
            return baum
        raise Fehler("#SYNTAX!")

    def argument(self) -> tuple:
        if (self.i + 2 < len(self.tokens) and self.tokens[self.i][0] == "name" and self.tokens[self.i + 1] == ("op", ":")
                and self.tokens[self.i + 2][0] == "name"):
            a, b = self.tokens[self.i][1], self.tokens[self.i + 2][1]
            if not (ZELLE.match(a) and ZELLE.match(b)):
                raise Fehler("#NAME?")
            self.i += 3
            return ("bereich", a, b)
        return self.vergleich()


class Tabelle:
    def __init__(self) -> None:
        self.zellen: dict[str, object] = {}  # Name -> float, Text oder Formeltext mit "="

    def setze(self, zelle: str, inhalt: object) -> None:
        name = zellname(zelle)
        if isinstance(inhalt, (int, float)) and not isinstance(inhalt, bool):
            self.zellen[name] = float(inhalt)
            return
        text = str(inhalt).strip()
        if not text:
            self.zellen.pop(name, None)
        elif text.startswith("=") or not ZAHL.match(text):
            self.zellen[name] = text
        else:
            self.zellen[name] = float(text.replace(",", "."))

    def formel(self, zelle: str) -> str | None:
        inhalt = self.zellen.get(zellname(zelle))
        return inhalt if isinstance(inhalt, str) and inhalt.startswith("=") else None

    def wert(self, zelle: str) -> object:
        try:
            return self._wert(zellname(zelle), ())
        except Fehler as f:
            return f.code

    def anzeige(self, zelle: str) -> str:
        return zeige(self.wert(zelle))

    # ---- Berechnung
    def _wert(self, name: str, pfad: tuple[str, ...]) -> object:
        inhalt = self.zellen.get(name)
        if not (isinstance(inhalt, str) and inhalt.startswith("=")):
            return inhalt
        if name in pfad:
            raise Fehler("#ZYKLUS!")
        return self._rechne(Leser(inhalt[1:]).formel(), pfad + (name,))

    def _zahl(self, wert: object) -> float:
        if wert is None:
            return 0.0
        if isinstance(wert, float):
            return wert
        raise Fehler("#WERT!")

    def _rechne(self, baum: tuple, pfad: tuple[str, ...]) -> object:
        art = baum[0]
        if art == "wert":
            return baum[1]
        if art == "zelle":
            return self._wert(baum[1], pfad)
        if art == "name":
            raise Fehler("#NAME?")
        if art == "bereich":
            raise Fehler("#SYNTAX!")
        if art in ("minus", "plus"):
            x = self._zahl(self._rechne(baum[1], pfad))
            return -x if art == "minus" else x
        if art == "rechne":
            a, b = self._zahl(self._rechne(baum[2], pfad)), self._zahl(self._rechne(baum[3], pfad))
            if baum[1] == "/":
                if b == 0:
                    raise Fehler("#DIV/0!")
                return a / b
            return {"+": a + b, "-": a - b, "*": a * b}[baum[1]]
        if art == "kette":
            return zeige(self._rechne(baum[1], pfad)) + zeige(self._rechne(baum[2], pfad))
        if art == "vgl":
            a, b = self._rechne(baum[2], pfad), self._rechne(baum[3], pfad)
            a = (0.0 if isinstance(b, float) else "") if a is None and b is not None else a
            b = (0.0 if isinstance(a, float) else "") if b is None and a is not None else b
            if baum[1] in ("=", "<>"):
                return (a == b) == (baum[1] == "=")
            if type(a) is not type(b) or not isinstance(a, (float, str)):
                raise Fehler("#WERT!")
            return {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[baum[1]]
        return self._funktion(baum[1], baum[2], pfad)

    def _zahlen(self, args: list[tuple], pfad: tuple[str, ...]) -> list[float]:
        zahlen = []
        for arg in args:
            if arg[0] == "bereich":
                (s1, z1), (s2, z2) = (ZELLE.match(arg[1]).groups(), ZELLE.match(arg[2]).groups())
                for zeile in range(min(int(z1), int(z2)), max(int(z1), int(z2)) + 1):
                    for spalte in range(min(ord(s1), ord(s2)), max(ord(s1), ord(s2)) + 1):
                        wert = self._wert(f"{chr(spalte)}{zeile}", pfad)
                        if isinstance(wert, float):
                            zahlen.append(wert)
            else:
                wert = self._rechne(arg, pfad)
                if wert is not None:
                    zahlen.append(self._zahl(wert))
        return zahlen

    def _funktion(self, name: str, args: list[tuple], pfad: tuple[str, ...]) -> object:
        if name in ("SUMME", "MITTEL", "MIN", "MAX", "ANZAHL"):
            zahlen = self._zahlen(args, pfad)
            if name == "SUMME":
                return float(sum(zahlen))
            if name == "ANZAHL":
                return float(len(zahlen))
            if name == "MITTEL":
                if not zahlen:
                    raise Fehler("#DIV/0!")
                return sum(zahlen) / len(zahlen)
            return (min(zahlen) if name == "MIN" else max(zahlen)) if zahlen else 0.0
        if name == "WENN":
            if len(args) != 3:
                raise Fehler("#WERT!")
            bedingung = self._rechne(args[0], pfad)
            if not isinstance(bedingung, bool):
                bedingung = self._zahl(bedingung) != 0
            return self._rechne(args[1] if bedingung else args[2], pfad)
        if name == "RUNDEN":
            if len(args) != 2:
                raise Fehler("#WERT!")
            return runde(self._zahl(self._rechne(args[0], pfad)), int(self._zahl(self._rechne(args[1], pfad))))
        raise Fehler("#NAME?")

    # ---- CSV
    def als_csv(self, formeln: bool = False) -> str:
        if not self.zellen:
            return ""
        zeilen = max(int(n[1:]) for n in self.zellen)
        spalten = max(ord(n[0]) for n in self.zellen) - ord("A") + 1
        puffer = io.StringIO()
        schreiber = csv.writer(puffer, delimiter=";", lineterminator="\n")
        for z in range(1, zeilen + 1):
            schreiber.writerow([self._eingabe(f"{chr(ord('A') + s)}{z}") if formeln else self.anzeige(f"{chr(ord('A') + s)}{z}")
                                for s in range(spalten)])
        return puffer.getvalue()[:-1]

    def _eingabe(self, name: str) -> str:
        inhalt = self.zellen.get(name)
        if isinstance(inhalt, float):
            return str(int(inhalt)) if inhalt == int(inhalt) else repr(inhalt).replace(".", ",")
        return "" if inhalt is None else str(inhalt)

    @classmethod
    def lade_csv(cls, text: str) -> Tabelle:
        tabelle = cls()
        for z, zeile in enumerate(csv.reader(io.StringIO(text), delimiter=";"), start=1):
            if z > 99 or len(zeile) > 26:
                raise ValueError("Die Tabelle fasst höchstens 26 Spalten und 99 Zeilen.")
            for s, feld in enumerate(zeile):
                tabelle.setze(f"{chr(ord('A') + s)}{z}", feld)
        return tabelle


def main(argv: list[str]) -> int:
    if not argv:
        print("Aufruf: python tabelle.py datei.csv [ZELLE ...]", file=sys.stderr)
        return 2
    try:
        tabelle = Tabelle.lade_csv(Path(argv[0]).read_text(encoding="utf-8"))
    except OSError as fehler:
        print(f"Fehler: {fehler}", file=sys.stderr)
        return 1
    if argv[1:]:
        for zelle in argv[1:]:
            print(tabelle.anzeige(zelle))
    else:
        print(tabelle.als_csv())
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
