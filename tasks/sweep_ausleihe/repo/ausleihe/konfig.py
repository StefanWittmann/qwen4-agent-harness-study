"""Einstellungen der Stadtbibliothek."""
from datetime import date

# Wochentage nach date.weekday(): 0 = Montag, 6 = Sonntag
SCHLIESS_WOCHENTAGE = {0, 6}

# Bundesweite Feiertage
FEIERTAGE = {
    date(2026, 1, 1), date(2026, 4, 3), date(2026, 4, 6), date(2026, 5, 1), date(2026, 5, 14),
    date(2026, 5, 25), date(2026, 10, 3), date(2026, 12, 25), date(2026, 12, 26),
    date(2027, 1, 1), date(2027, 3, 26), date(2027, 3, 29), date(2027, 5, 1), date(2027, 5, 6),
    date(2027, 5, 17), date(2027, 10, 3), date(2027, 12, 25), date(2027, 12, 26),
}

# Weitere Tage, an denen das Haus geschlossen bleibt
SONDER_SCHLIESSTAGE = {date(2026, 12, 24), date(2026, 12, 31), date(2027, 12, 24), date(2027, 12, 31)}

MEDIENARTEN = ("buch", "dvd", "zeitschrift", "spiel")

LEIHFRIST_TAGE = {"buch": 28, "dvd": 7, "zeitschrift": 14, "spiel": 21}

# Cent je Verspätungstag
GEBUEHR_JE_TAG = {"buch": 25, "dvd": 100, "zeitschrift": 10, "spiel": 50}

KULANZTAGE = 1

# Höchstbetrag der Säumnisgebühr in Cent
GEBUEHR_DECKEL = 1500

# Offene Gebühren in Cent, ab denen das Konto gesperrt ist
KONTO_SPERRE_AB = 1000

MAX_VERLAENGERUNGEN = 2

# Gleichzeitig offene Ausleihen je Kategorie
HOECHSTZAHL = {"erwachsen": 20, "kind": 10}

STANDARD_KATEGORIE = "erwachsen"

# Datumsanzeige im Bericht
DATUMSFORMAT = "%d.%m.%Y"
