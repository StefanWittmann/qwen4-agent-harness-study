"""Produktkatalog mit Staffelpreisen."""
import json
from pathlib import Path

from shop.money import to_cents


class UnknownProduct(KeyError):
    pass


class Catalog:
    def __init__(self, path: str | Path):
        self.products = json.loads(Path(path).read_text(encoding="utf-8"))

    def name(self, sku: str) -> str:
        return self._product(sku)["name"]

    def unit_price(self, sku: str, qty: int) -> int:
        """Stückpreis in Cent für die Menge qty.

        Ohne Staffel gilt der Grundpreis. Mit Staffeln gilt der Preis der Staffel mit der höchsten Mindestmenge,
        die qty erreicht. Die Reihenfolge der Staffeln in der Datei ist beliebig.
        """
        product = self._product(sku)
        price = to_cents(product["price"])
        for tier in sorted(product.get("tiers", []), key=lambda t: t["min_qty"]):
            if qty >= tier["min_qty"]:
                price = to_cents(tier["price"])
        return price

    def _product(self, sku: str) -> dict:
        try:
            return self.products[sku]
        except KeyError:
            raise UnknownProduct(sku) from None
