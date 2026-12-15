"""Einstellungen eines Nutzers mit Standardwerten zusammenführen."""

STANDARD = {"sprache": "de", "einheit": "km", "nachkommastellen": 1}


def zusammenfuehren(eigene, standard=STANDARD):
    """Gibt die gültigen Einstellungen zurück: standard, überschrieben von eigene.

    Leere Werte in eigene ("" oder None) überschreiben nichts. Die übergebenen Dicts bleiben unverändert.
    """
    ergebnis = dict(standard)
    for schluessel, wert in eigene.items():
        if wert is not None and wert != "":
            ergebnis[schluessel] = wert
    return ergebnis
