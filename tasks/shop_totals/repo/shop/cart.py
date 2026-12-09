"""Warenkorb: sammelt Mengen je Artikel und bildet daraus Positionen."""
from dataclasses import dataclass

from shop.catalog import Catalog


@dataclass(frozen=True)
class Line:
    sku: str
    name: str
    qty: int
    unit: int  # Cent
    total: int  # Cent


class Cart:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self._qty: dict[str, int] = {}

    def add(self, sku: str, qty: int = 1) -> None:
        if qty < 1:
            raise ValueError("Menge muss mindestens 1 sein")
        self.catalog.name(sku)  # unbekannte Artikel sofort ablehnen
        self._qty[sku] = self._qty.get(sku, 0) + qty

    def lines(self) -> list[Line]:
        """Eine Position je Artikel. Der Staffelpreis richtet sich nach der Gesamtmenge des Artikels."""
        result = []
        for sku, qty in self._qty.items():
            unit = self.catalog.unit_price(sku, qty)
            result.append(Line(sku, self.catalog.name(sku), qty, unit, unit * qty))
        return result
