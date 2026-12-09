import json

import pytest

from shop.cart import Cart
from shop.catalog import Catalog, UnknownProduct
from shop.invoice import build_invoice
from shop.money import percent, to_cents


@pytest.mark.parametrize("text, cents", [("19.99", 1999), ("0.29", 29), ("1.15", 115), ("4.35", 435), ("0.07", 7),
                                          ("7", 700), ("34.90", 3490), ("1000.01", 100001), ("0.57", 57)])
def test_to_cents_is_exact(text, cents):
    assert to_cents(text) == cents


@pytest.mark.parametrize("cents, rate, expected", [(50, 5, 3), (250, 5, 13), (150, 19, 29), (350, 19, 67),
                                                   (1999, 19, 380), (100, 19, 19), (10, 4, 0), (0, 19, 0)])
def test_percent_rounds_half_up(cents, rate, expected):
    assert percent(cents, rate) == expected


def test_tiers_in_any_order(tmp_path):
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"x": {"name": "X", "price": "2.00", "tiers": [
        {"min_qty": 100, "price": "1.00"}, {"min_qty": 5, "price": "1.80"}, {"min_qty": 20, "price": "1.50"}]}}))
    catalog = Catalog(path)
    assert [catalog.unit_price("x", q) for q in (1, 5, 19, 20, 99, 100, 500)] == [200, 180, 180, 150, 150, 100, 100]


def test_invoice_with_tier_and_discount(tmp_path):
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"a": {"name": "A", "price": "0.29", "tiers": [{"min_qty": 10, "price": "0.25"}]},
                                "b": {"name": "B", "price": "4.35"}}))
    cart = Cart(Catalog(path))
    cart.add("a", 10)
    cart.add("b", 1)
    invoice = build_invoice(cart, discount_percent=5)
    # netto 250 + 435 = 685, Rabatt 34,25 -> 34, USt auf 651 = 123,69 -> 124
    assert (invoice["net"], invoice["discount"], invoice["vat"], invoice["gross"]) == (685, 34, 124, 775)


def test_unknown_product_still_rejected(tmp_path):
    path = tmp_path / "p.json"
    path.write_text(json.dumps({"a": {"name": "A", "price": "1.00"}}))
    with pytest.raises(UnknownProduct):
        Cart(Catalog(path)).add("gibtsnicht")
