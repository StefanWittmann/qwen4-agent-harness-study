"""Export des Journals als CSV für die Buchhaltung."""
from lager.bestand import Bestand


def journal_csv(bestand: Bestand) -> str:
    """Kopfzeile und eine Zeile je Buchung: typ;artikel;menge."""
    zeilen = ["typ;artikel;menge"] + [f"{typ};{artikel_nr};{menge}" for typ, artikel_nr, menge in bestand.journal]
    return "\n".join(zeilen) + "\n"
