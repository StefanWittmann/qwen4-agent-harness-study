# Erweiterung: Nachtanteil im Schichtbericht

Als Nacht gelten die Uhrzeiten von 22:00 (einschließlich) bis 06:00 (ausschließlich), also über Mitternacht hinweg.

## Neue Funktion `nachtMinuten(schicht)` in `src/schicht.mjs`

Liefert, wie viele bezahlte Minuten einer Schicht in der Nacht liegen.

- Grundlage ist der Zeitraum von `start` bis `ende` (Schichten über Mitternacht zählen wie bisher, `ende <= start`
  bedeutet: Ende am Folgetag). Der Überlappungsteil mit der Nacht heißt Nachtroh, der Rest Tagroh.
- Die Pause (`pauseMin`) wird zuerst vom Tagroh abgezogen. Nur was von der Pause dann noch übrig ist, mindert die
  Nacht. Das Ergebnis wird nie negativ.
  Beispiel: 18:00-02:00 mit 30 Minuten Pause: Tagroh 240, Nachtroh 240, die Pause kommt vom Tag, Nacht = 240.
  Beispiel: 22:00-06:00 mit 30 Minuten Pause: Tagroh 0, Nacht = 480 - 30 = 450.
- Eine Schicht mit `ende == start` dauert 24 Stunden (wie bisher), davon 480 Minuten Nacht (vor Pause).

## Bericht

- `erstelleBericht(schichten, { nacht: true })` liefert je Person zusätzlich das Feld `nachtMinuten` (Summe über alle
  Schichten der Person). Ohne die Option bleiben die Zeilen genau wie bisher (kein zusätzliches Feld).
- `formatBericht(zeilen)` hängt eine Spalte `Nacht` an (Format wie `Stunden`, also `h:mm`), aber nur, wenn die Zeilen
  das Feld `nachtMinuten` haben. Ohne das Feld bleibt die Ausgabe unverändert.
- Die Kopfzeile bekommt dann den Zusatz `  Nacht` (zwei Leerzeichen davor).
