# Erweiterung: Überstunden

Die Stundentabelle soll auf Wunsch zeigen, wie viele Überstunden jede Person gemacht hat. Das Verhalten ohne die
neue Option bleibt genau wie bisher.

## Neue API im Paket `stunden`

- `type Optionen struct{ SollMinutenProWoche int }` — wöchentliche Sollarbeitszeit in Minuten. `0` heißt: keine
  Überstundenauswertung.
- `Zeile` bekommt das Feld `Ueberstunden int` (Minuten).
- `func AuswertenMit(schichten []Schicht, opt Optionen) ([]Zeile, error)` — wie `Auswerten`, füllt zusätzlich
  `Ueberstunden`. Ist `SollMinutenProWoche` negativ, kommt ein Fehler zurück (und kein Ergebnis).
- `func TabelleMit(zeilen []Zeile, opt Optionen) string` — wie `Tabelle`; bei `SollMinutenProWoche == 0` ist die
  Ausgabe Zeichen für Zeichen gleich der von `Tabelle`.
- `Auswerten` und `Tabelle` bleiben unverändert benutzbar (Ergebnis wie bisher, `Ueberstunden` ist 0).

## Regeln

1. Eine Woche ist die ISO-Kalenderwoche (Montag bis Sonntag, `time.ISOWeek`, also mit Jahreswechsel: der
   2024-12-30 gehört zu Woche 1 von 2025). Eine Schicht zählt komplett in die Woche ihres Beginns (`Datum`),
   auch wenn sie über Mitternacht in die nächste Woche reicht.
2. Überstunden einer Person = Summe über alle Wochen von `max(0, bezahlte Minuten der Woche - Soll)`. Wochen
   werden einzeln bewertet; eine Woche unter Soll gleicht keine andere aus. Bezahlte Minuten sind `Netto()`.
3. Bei `Soll > 0` hat die Tabelle eine vierte Spalte mit der Überschrift `Ueberstunden` (ASCII), rechtsbündig,
   Werte im Format `H:MM` wie `Dauer`. Die Zeile `Gesamt` summiert auch diese Spalte. Layout (Trennung durch zwei
   Leerzeichen, keine Leerzeichen am Zeilenende) wie in `Tabelle`.
4. Personen ohne Überstunden zeigen `0:00`.

## Kommandozeile

`stunden -soll <Stunden>` (vor den Argumenten von `Lauf`): Sollstunden pro Woche als Dezimalzahl, Punkt oder Komma
als Trenner (`40`, `37.5`, `37,5`). Umrechnung in Minuten, auf ganze Minuten gerundet (37,5 → 2250). `0` oder
fehlende Option: keine Überstundenspalte. Negativer oder nicht lesbarer Wert: `Lauf` gibt einen Fehler zurück,
dessen Text `soll` enthält, und schreibt nichts nach `out`.
