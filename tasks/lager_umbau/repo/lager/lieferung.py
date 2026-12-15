"""Wareneingang: Ein Lieferschein wird Position für Position eingebucht."""
from lager.bestand import Bestand


def wareneingang(bestand: Bestand, lieferschein: list[tuple[str, int]]) -> int:
    """Bucht alle Positionen (artikel_nr, menge) ein und gibt die Stückzahl zurück. Positionen mit Menge 0 entfallen."""
    stueck = 0
    for artikel_nr, menge in lieferschein:
        if menge == 0:
            continue
        bestand.buche(artikel_nr, menge, "ein")
        stueck += menge
    return stueck
