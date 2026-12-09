"""Rechnung aus einem Warenkorb: Netto, Rabatt, Umsatzsteuer, Brutto."""
from shop.cart import Cart
from shop.money import fmt, percent

VAT_RATE = 19


def build_invoice(cart: Cart, discount_percent: int = 0) -> dict:
    """Der Rabatt geht vom Netto ab, die Umsatzsteuer wird auf das rabattierte Netto gerechnet."""
    lines = cart.lines()
    net = sum(line.total for line in lines)
    discount = percent(net, discount_percent)
    vat = percent(net - discount, VAT_RATE)
    return {"lines": lines, "net": net, "discount": discount, "vat": vat, "gross": net - discount + vat}


def render(invoice: dict) -> str:
    rows = [f"{line.qty:>4} x {line.name:<22} {fmt(line.total):>12}" for line in invoice["lines"]]
    rows.append(f"{'Netto':<29} {fmt(invoice['net']):>12}")
    if invoice["discount"]:
        rows.append(f"{'Rabatt':<29} {'-' + fmt(invoice['discount']):>12}")
    rows.append(f"{'USt ' + str(VAT_RATE) + ' %':<29} {fmt(invoice['vat']):>12}")
    rows.append(f"{'Brutto':<29} {fmt(invoice['gross']):>12}")
    return "\n".join(rows)
