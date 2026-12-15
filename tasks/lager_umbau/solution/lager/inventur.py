"""Inventur: Der gezählte Bestand ersetzt den gebuchten, über Korrekturbuchungen."""
from lager.bestand import Bestand


def korrigiere(bestand: Bestand, gezaehlt: dict[str, int]) -> dict[str, int]:
    """Gleicht den Bestand an die Zählung an und gibt je Artikel die Abweichung zurück (gezählt minus gebucht).
    Artikel ohne Abweichung bekommen keine Buchung."""
    abweichungen = {}
    for artikel_nr, ist in sorted(gezaehlt.items()):
        differenz = ist - bestand.menge(artikel_nr)
        if differenz:
            if differenz > 0:
                bestand.einbuchen(artikel_nr, differenz)
            else:
                bestand.ausbuchen(artikel_nr, -differenz)
            abweichungen[artikel_nr] = differenz
    return abweichungen


def unter_mindestbestand(bestand: Bestand, artikel: dict[str, dict]) -> list[str]:
    """Artikelnummern, deren Bestand unter dem Mindestbestand aus den Stammdaten liegt."""
    return sorted(nr for nr, daten in artikel.items() if bestand.menge(nr) < daten.get("mindestbestand", 0))
