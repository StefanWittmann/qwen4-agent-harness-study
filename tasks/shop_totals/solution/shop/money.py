"""Geldbeträge als ganze Cent. Kein Betrag wird als Kommazahl weitergereicht."""
from decimal import ROUND_HALF_UP, Decimal


def to_cents(amount: str) -> int:
    """Wandelt einen Preis wie '19.99' exakt in Cent um: '19.99' -> 1999, '0.29' -> 29, '7' -> 700."""
    return int((Decimal(str(amount)) * 100).to_integral_value(ROUND_HALF_UP))


def percent(cents: int, rate: int) -> int:
    """rate Prozent von cents in ganzen Cent, kaufmännisch gerundet: ab einem halben Cent wird aufgerundet."""
    return int((Decimal(cents) * rate / 100).to_integral_value(ROUND_HALF_UP))


def fmt(cents: int) -> str:
    """1999 -> '19,99 €'"""
    return f"{cents // 100},{cents % 100:02d} €"
