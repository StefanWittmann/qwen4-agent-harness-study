"""Retouren: Unbeschädigte Ware geht zurück ins Lager."""
from lager.bestand import Bestand


def retoure(bestand: Bestand, artikel_nr: str, menge: int, beschaedigt: int = 0) -> int:
    """Bucht die unbeschädigten Stücke wieder ein und gibt ihre Zahl zurück."""
    if not 0 <= beschaedigt <= menge:
        raise ValueError("beschaedigt muss zwischen 0 und menge liegen.")
    gut = menge - beschaedigt
    if gut:
        bestand.buche(artikel_nr, gut, "ein")
    return gut
