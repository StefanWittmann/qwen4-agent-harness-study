# ausleihe

Ausleihe der Stadtbibliothek: Bestand, Mitglieder, Ausleihen mit Fristen und Verlängerungen, Säumnisgebühren,
Suche im Katalog, CSV-Ein- und -Ausgabe und ein Mahnbericht. Alle Geldbeträge sind ganze Cent. Die fachlichen Regeln
(Öffnungstage, Fristen, Gebühren, Sperren) stehen in [docs/REGELN.md](docs/REGELN.md).

## Module

| Modul | Inhalt |
|---|---|
| `konfig.py` | Schließtage, Leihfristen, Gebührensätze und Grenzen |
| `geld.py` | Beträge lesen und anzeigen (`"12,50"` ↔ 1250) |
| `kalender.py` | Öffnungstage und Verspätungstage |
| `fristen.py` | Fälligkeit einer Ausleihe oder Verlängerung |
| `medien.py`, `mitglieder.py` | Datensätze für Bestand und Mitglieder |
| `gebuehren.py` | Säumnisgebühr je Medium und je Mitglied |
| `ausleihen.py` | `Verwaltung`: verleihen, verlängern, zurückgeben |
| `suche.py` | Katalogsuche nach Titel und Autor |
| `csv_io.py` | CSV-Dateien lesen und schreiben |
| `bericht.py` | Mahnbericht zu einem Stichtag |

## Suche

`suche(bestand, anfrage, art=None)` sucht in Titel und Autor. Groß- und Kleinschreibung spielen keine Rolle, ebenso
wenig die Schreibweise von Umlauten und ß: `"Müller"`, `"mueller"` und `"MÜLLER"` finden dieselben Medien, `"Straße"`
und `"strasse"` ebenfalls. Bei mehreren Wörtern muss jedes Wort vorkommen. Eine leere Anfrage liefert keine Treffer.
Die Treffer sind nach Titel sortiert.

## CSV-Dateien

Alle Dateien sind UTF-8 mit Semikolon als Trennzeichen und einer Kopfzeile. Datumsangaben stehen in allen
CSV-Dateien als `JJJJ-MM-TT`, Beträge in deutscher Schreibweise (`12,50`).

- `medien.csv`: `signatur;titel;autor;art;jahr` (Autor und Jahr dürfen leer sein)
- `mitglieder.csv`: `nummer;name;kategorie;offene_gebuehren` (leere Kategorie heißt `erwachsen`)
- `ausleihen.csv`: `signatur;mitglied;ausgeliehen;faellig;rueckgabe;verlaengerungen` (leere `rueckgabe` heißt:
  noch nicht zurückgegeben)

Beim Einlesen werden unlesbare Zeilen (fehlende Pflichtfelder, ungültiges Datum, unbekannte Medienart) übersprungen.
So hält eine einzelne kaputte Zeile aus der Altdatenübernahme nicht den ganzen Import auf; die übrigen Zeilen werden
gelesen. `ausleihen_speichern` schreibt Ausleihen im selben Format, das `ausleihen_laden` liest: Eine exportierte Datei
lässt sich unverändert wieder einlesen und ergibt dieselben Ausleihen.

## Mahnbericht

```
python -m ausleihe.bericht daten 2026-12-01
```

liest `medien.csv`, `mitglieder.csv` und `ausleihen.csv` aus dem Ordner und gibt den Mahnbericht zum Stichtag aus. Für
die Beispieldaten in `daten/` sieht er so aus wie [daten/beispiel_bericht.txt](daten/beispiel_bericht.txt). Die
Zeile mit dem Datum `2026-13-01` in `ausleihen.csv` ist absichtlich kaputt und wird übersprungen.

## Tests

```
pytest
```
