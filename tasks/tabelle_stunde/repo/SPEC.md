# Spezifikation: tabelle.py

Eine Datei `tabelle.py` im Hauptordner, nur Standardbibliothek. Sie enthält die Klasse `Tabelle` und eine
Kommandozeile.

## 1. Zellen und Eingaben

- Zellnamen bestehen aus einem Buchstaben A bis Z und einer Zeile 1 bis 99: `A1`, `c12`, `Z99`. Groß- und
  Kleinschreibung ist egal. Jeder andere Name (`A0`, `AA1`, `1A`, `A100`, leer) löst in allen Methoden `ValueError` aus.
- `Tabelle()` ist leer. `setze(zelle, inhalt)` legt den Inhalt einer Zelle fest:
  - `int` oder `float`: eine Zahl.
  - Text, vorher von Leerzeichen am Rand befreit:
    - leer: die Zelle wird geleert,
    - beginnt mit `=`: eine Formel,
    - sieht aus wie eine Zahl (`12`, `-3`, `2,5`, `2.5`): eine Zahl (Dezimalkomma oder Dezimalpunkt),
    - alles andere: Text.
- `wert(zelle)` gibt den berechneten Wert zurück: Zahlen immer als `float`, Text als `str`, Wahrheitswerte als
  `bool`, eine leere Zelle als `None`, einen Fehler als seinen Code (siehe Abschnitt 6).
- `formel(zelle)` gibt bei einer Formelzelle den Formeltext mit führendem `=` zurück, sonst `None`.
- Werte sind immer aktuell: Ändert sich eine Zelle, ändern sich alle Zellen, die von ihr abhängen.

## 2. Formeln: Rechnen

- Zahlen (`2`, `2,5`, `2.5`), Zellbezüge (`A1`, `b2`), Klammern.
- Operatoren mit üblichem Vorrang: `*` und `/` vor `+` und `-`, davor das Vorzeichen (`-A1`, `+3`).
- Leerzeichen sind überall erlaubt.
- Eine leere Zelle zählt beim Rechnen als 0.

## 3. Formeln: Vergleiche, Text, Wahrheitswerte

- Vergleiche `=`, `<>`, `<`, `>`, `<=`, `>=` binden schwächer als alles andere und ergeben `True` oder `False`.
- `WAHR` und `FALSCH` sind die Wahrheitswerte.
- Text steht in doppelten Anführungszeichen: `"Hallo"`.
- `&` verkettet zwei Werte zu Text und bindet schwächer als `+` und `-`, aber stärker als Vergleiche. Zahlen und
  Wahrheitswerte werden dabei wie in `anzeige` (Abschnitt 7) geschrieben, eine leere Zelle als leerer Text.

## 4. Funktionen

Funktionsnamen sind unabhängig von Groß- und Kleinschreibung. Argumente trennt ein Semikolon. Ein Argument ist ein
Ausdruck oder ein Bereich `A1:B3` (alle Zellen des Rechtecks; die Ecken dürfen in beliebiger Reihenfolge stehen).

- `SUMME(...)`, `MITTEL(...)`, `MIN(...)`, `MAX(...)`, `ANZAHL(...)`: rechnen über alle Zahlen ihrer Argumente.
  In einem Bereich werden Text, Wahrheitswerte und leere Zellen übersprungen. `ANZAHL` zählt die Zahlen.
  Ohne jede Zahl ergeben `SUMME`, `MIN`, `MAX` und `ANZAHL` 0, `MITTEL` ergibt `#DIV/0!`.
  Ein einzelnes Argument (kein Bereich) muss eine Zahl ergeben: Text führt zu `#WERT!`, eine leere Zelle wird
  übersprungen.
- `WENN(bedingung; dann; sonst)`: Nur der gewählte Zweig wird berechnet. Die Bedingung ist ein Wahrheitswert oder
  eine Zahl (0 ist falsch).
- `RUNDEN(zahl; stellen)`: kaufmännisches Runden (die 5 rundet vom Nullpunkt weg), gerechnet mit der kürzesten
  Dezimaldarstellung der Zahl: `RUNDEN(1,005; 2)` ist 1,01, `RUNDEN(-2,5; 0)` ist -3. Negative Stellen runden vor
  dem Komma: `RUNDEN(1250; -2)` ist 1300.

## 5. Abhängigkeiten und Zyklen

- Hängt eine Zelle direkt oder über andere Zellen von sich selbst ab, ist ihr Wert `#ZYKLUS!`. Das gilt auch für
  jede Zelle, die von einer solchen Zelle abhängt.
- Wird der Zyklus aufgelöst, rechnen alle Zellen wieder normal.

## 6. Fehler

Ein Fehler ist ein Wert: `wert` gibt den Code als Text zurück, es wird keine Ausnahme ausgelöst.

| Code | Wann |
|---|---|
| `#DIV/0!` | Division durch null; `MITTEL` ohne Zahlen |
| `#WERT!` | Rechnen (`+ - * /`, Vorzeichen) mit Text |
| `#NAME?` | unbekannte Funktion oder unbekannter Name (`=FOO(1)`, `=ABC`) |
| `#SYNTAX!` | die Formel lässt sich nicht lesen (`=1+`, `=(1`, `=1 2`, `=`) |
| `#ZYKLUS!` | siehe Abschnitt 5 |

Fehler pflanzen sich fort: Wer mit einer Fehlerzelle rechnet, sie vergleicht, verkettet oder in einem Bereich
einer Funktion hat, bekommt denselben Fehler. Ausnahme: der nicht gewählte Zweig von `WENN`.

## 7. Anzeige

`anzeige(zelle)` gibt den Wert als Text zurück:

- leere Zelle: leerer Text,
- ganze Zahl: ohne Nachkommastellen (`42`, `-7`),
- andere Zahl: kaufmännisch auf zwei Stellen gerundet, Dezimalkomma, ohne Nullen am Ende (`3,14`, `2,5`, `0,13`);
  wird daraus null, dann `0`,
- Wahrheitswert: `WAHR` oder `FALSCH`,
- Text und Fehlercodes unverändert.

## 8. CSV

- `als_csv()` gibt die Tabelle als Text zurück: Zeilen 1 bis zur letzten belegten Zeile, Spalten A bis zur letzten
  belegten Spalte, jede Zelle wie in `anzeige`. Trenner ist das Semikolon, Zeilen trennt `\n`, am Ende steht kein
  Zeilenumbruch. Felder mit Semikolon, Anführungszeichen oder Zeilenumbruch werden wie in Pythons `csv`-Modul in
  Anführungszeichen gesetzt. Eine leere Tabelle ergibt leeren Text.
- `als_csv(formeln=True)` schreibt statt der Werte die Eingaben: Formeln als Formeltext, Text unverändert, Zahlen
  mit Dezimalkomma in voller Genauigkeit (`0,125`, ganze Zahlen ohne Nachkommastellen).
- `Tabelle.lade_csv(text)` (Klassenmethode) liest solchen Text und setzt jedes Feld mit `setze`. Mehr als 26 Spalten
  oder 99 Zeilen lösen `ValueError` aus.

## 9. Kommandozeile

- `python tabelle.py datei.csv` lädt die Datei (UTF-8) und gibt `als_csv()` aus.
- `python tabelle.py datei.csv A1 B2` gibt stattdessen je genannter Zelle eine Zeile mit `anzeige` aus.
- Fehlt die Datei, endet das Programm mit Code 1 und einer Meldung auf der Fehlerausgabe.
