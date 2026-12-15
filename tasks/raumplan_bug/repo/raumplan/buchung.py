"""Eine Buchung: ein Raum, ein Zeitraum an einem Tag."""
from __future__ import annotations

from dataclasses import dataclass, field

from raumplan import zeit


@dataclass(frozen=True, order=True)
class Buchung:
    """Sortiert wird nach Start, dann nach Ende. Das Ende gehört nicht mehr zur Buchung."""
    start: int
    ende: int
    raum: str = field(compare=False)
    titel: str = field(compare=False, default="")

    def __post_init__(self) -> None:
        if self.ende <= self.start:
            raise ValueError(f"Buchung endet nicht nach ihrem Start: {self.titel or self.raum}")

    @classmethod
    def aus_text(cls, raum: str, von: str, bis: str, titel: str = "") -> Buchung:
        return cls(zeit.parse(von), zeit.parse(bis), raum, titel)

    @property
    def dauer(self) -> int:
        return self.ende - self.start
