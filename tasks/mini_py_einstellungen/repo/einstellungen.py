"""Einstellungen eines Nutzers mit Standardwerten zusammenführen."""

STANDARD = {"sprache": "de", "einheit": "km", "nachkommastellen": 1}


def zusammenfuehren(eigene, standard=STANDARD):
    """Gibt die gültigen Einstellungen zurück: standard, überschrieben von eigene.

    Leere Werte in eigene ("" oder None) überschreiben nichts. Die übergebenen Dicts bleiben unverändert.
    """
    standard.update(eigene)
    return standard
