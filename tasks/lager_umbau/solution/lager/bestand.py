"""Der Lagerbestand: Mengen je Artikelnummer und ein Journal aller Buchungen."""
from __future__ import annotations

import json
from pathlib import Path


class ZuWenigBestand(Exception):
    pass


class Bestand:
    def __init__(self, mengen: dict[str, int] | None = None, journal: list[tuple[str, str, int]] | None = None) -> None:
        self._mengen = dict(mengen or {})
        self.journal = [tuple(e) for e in (journal or [])]

    def menge(self, artikel_nr: str) -> int:
        return self._mengen.get(artikel_nr, 0)

    def artikel(self) -> list[str]:
        return sorted(self._mengen)

    def einbuchen(self, artikel_nr: str, menge: int) -> None:
        """Bucht `menge` Stück ein und schreibt einen Eintrag ins Journal."""
        self._pruefe(menge)
        self._mengen[artikel_nr] = self.menge(artikel_nr) + menge
        self.journal.append(("ein", artikel_nr, menge))

    def ausbuchen(self, artikel_nr: str, menge: int) -> None:
        """Bucht `menge` Stück aus und schreibt einen Eintrag ins Journal. Wirft ZuWenigBestand, wenn Ware fehlt."""
        self._pruefe(menge)
        if self.menge(artikel_nr) < menge:
            raise ZuWenigBestand(f"{artikel_nr}: {self.menge(artikel_nr)} da, {menge} verlangt")
        self._mengen[artikel_nr] = self.menge(artikel_nr) - menge
        self.journal.append(("aus", artikel_nr, menge))

    @staticmethod
    def _pruefe(menge: int) -> None:
        if menge <= 0:
            raise ValueError("Die Menge muss größer als null sein.")

    def speichere(self, pfad: str | Path) -> None:
        Path(pfad).write_text(json.dumps({"mengen": self._mengen, "journal": self.journal}, indent=1), encoding="utf-8")

    @classmethod
    def lade(cls, pfad: str | Path) -> Bestand:
        pfad = Path(pfad)
        if not pfad.exists():
            return cls()
        daten = json.loads(pfad.read_text(encoding="utf-8"))
        return cls(daten.get("mengen"), daten.get("journal"))
