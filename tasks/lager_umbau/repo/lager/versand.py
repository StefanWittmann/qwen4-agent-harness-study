"""Versand: Ein Auftrag wird ganz oder gar nicht kommissioniert."""
from lager.bestand import Bestand, ZuWenigBestand


def kommissionieren(bestand: Bestand, auftrag: list[tuple[str, int]]) -> None:
    """Bucht alle Positionen aus. Fehlt bei einer Position Ware, werden die schon entnommenen zurückgelegt
    und der Fehler weitergereicht: Der Bestand ist danach wie vorher."""
    entnommen: list[tuple[str, int]] = []
    try:
        for artikel_nr, menge in auftrag:
            bestand.buche(artikel_nr, menge, "aus")
            entnommen.append((artikel_nr, menge))
    except ZuWenigBestand:
        for artikel_nr, menge in reversed(entnommen):
            bestand.buche(artikel_nr, menge, typ="ein")
        raise
