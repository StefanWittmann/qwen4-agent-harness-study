"""Geldbeträge in ganzen Cent."""


def parse_euro(text: str) -> int:
    """Liest einen Betrag in deutscher Schreibweise: "12,50" -> 1250, "1.234,5" -> 123450, "7" -> 700."""
    text = text.strip().removesuffix("€").strip()
    negativ = text.startswith("-")
    text = text.lstrip("-").replace(".", "")
    euro, _, cent = text.partition(",")
    if len(cent) > 2 or not (euro or cent):
        raise ValueError(f"kein Betrag: {text!r}")
    wert = int(euro or "0") * 100 + int(cent.ljust(2, "0") if cent else "0")
    return -wert if negativ else wert


def format_euro(cent: int) -> str:
    """1250 -> "12,50 €", 123450 -> "1.234,50 €"."""
    vorzeichen = "-" if cent < 0 else ""
    euro, rest = divmod(abs(cent), 100)
    return f"{vorzeichen}{euro:,}".replace(",", ".") + f",{rest:02d} €"
