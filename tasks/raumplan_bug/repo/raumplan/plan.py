"""Der Plan eines Tages: alle Buchungen, nach Raum abrufbar."""
from __future__ import annotations

import json
from pathlib import Path

from raumplan.buchung import Buchung


class Plan:
    def __init__(self, buchungen: list[Buchung] | None = None) -> None:
        self.buchungen = list(buchungen or [])

    @classmethod
    def aus_datei(cls, pfad: str | Path) -> Plan:
        """Liest eine JSON-Liste aus Einträgen {"raum", "von", "bis", "titel"}."""
        daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
        return cls([Buchung.aus_text(e["raum"], e["von"], e["bis"], e.get("titel", "")) for e in daten])

    def buche(self, raum: str, von: str, bis: str, titel: str = "") -> Buchung:
        neu = Buchung.aus_text(raum, von, bis, titel)
        self.buchungen.append(neu)
        return neu

    def raeume(self) -> list[str]:
        return sorted({b.raum for b in self.buchungen})

    def fuer_raum(self, raum: str) -> list[Buchung]:
        return [b for b in self.buchungen if b.raum == raum]
