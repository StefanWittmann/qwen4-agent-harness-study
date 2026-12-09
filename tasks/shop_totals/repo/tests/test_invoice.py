from pathlib import Path

import pytest

from shop.cart import Cart
from shop.catalog import Catalog
from shop.invoice import build_invoice, render

DATA = Path(__file__).resolve().parent.parent / "data" / "products.json"


@pytest.fixture
def cart():
    return Cart(Catalog(DATA))


def test_single_item(cart):
    cart.add("kabel")
    invoice = build_invoice(cart)
    assert invoice["net"] == 1999
    assert invoice["gross"] == 2379


def test_large_order_gets_best_tier(cart):
    cart.add("schraube", 40)
    cart.add("schraube", 20)
    invoice = build_invoice(cart)
    assert invoice["net"] == 1800


def test_vat_on_small_amount(cart):
    cart.add("duebel")
    invoice = build_invoice(cart)
    assert (invoice["net"], invoice["vat"], invoice["gross"]) == (150, 29, 179)


def test_discount(cart):
    cart.add("lampe", 2)
    invoice = build_invoice(cart, discount_percent=10)
    assert (invoice["net"], invoice["discount"]) == (6980, 698)
    assert "Rabatt" in render(invoice)
