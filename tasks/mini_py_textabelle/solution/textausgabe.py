"""Text für die Ausgabe im Terminal aufbereiten."""


def kuerzen(text, laenge):
    """Kürzt text auf höchstens laenge Zeichen; gekürzter Text endet mit "…"."""
    if len(text) <= laenge:
        return text
    return text[:laenge - 1] + "…"


def als_tabelle(zeilen):
    """Formatiert zeilen (eine Liste von Listen mit Texten) als Texttabelle.

    Jede Spalte ist so breit wie ihr längster Eintrag. Einträge stehen linksbündig und werden mit Leerzeichen
    aufgefüllt, Spalten werden durch " | " getrennt. Keine Zeile endet mit einem Leerzeichen.
    Ergebnis: die Zeilen, verbunden mit "\\n", ohne Zeilenumbruch am Ende.
    """
    breiten = [max(len(zeile[i]) for zeile in zeilen) for i in range(len(zeilen[0]))]
    return "\n".join(" | ".join(eintrag.ljust(breite) for eintrag, breite in zip(zeile, breiten)).rstrip()
                     for zeile in zeilen)
