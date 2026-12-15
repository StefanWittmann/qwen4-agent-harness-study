# Erweiterung: Mahnliste und offene Posten

## 1. `Get-Mahnliste -Rechnungen <object[]> -Stichtag <datetime>`

Gibt je überfälliger, unbezahlter Rechnung eine Zeile aus. Eingabe sind die Objekte aus `Import-Rechnungen`.

- Unbezahlt heißt: `Bezahlt` ist `$null`.
- Überfällig heißt: `Faellig` liegt vor dem Stichtag (nur Datumsteil zählt). Fällig am Stichtag selbst ist noch
  nicht überfällig.
- `TageUeberfaellig` = ganze Tage zwischen `Faellig` und Stichtag (Fälligkeit 1.3., Stichtag 4.3. = 3).
- `Mahnstufe` nach Tagen: 1 bis 14 Tage = 1, 15 bis 30 Tage = 2, ab 31 Tage = 3.
- `Mahngebuehr` je Stufe: 1 = 0, 2 = 5, 3 = 10 (Zahlen in Euro).
- `Verzugszinsen` = Brutto * 0,05 * TageUeberfaellig / 365, kaufmännisch auf zwei Nachkommastellen gerundet
  (`[math]::Round(x, 2, [MidpointRounding]::AwayFromZero)`).
- `Forderung` = Brutto + Mahngebuehr + Verzugszinsen.
- Ausgabespalten in dieser Reihenfolge: `Nummer`, `Kunde`, `Brutto`, `TageUeberfaellig`, `Mahnstufe`, `Mahngebuehr`,
  `Verzugszinsen`, `Forderung`.
- Sortierung: meiste überfällige Tage zuerst, bei Gleichstand nach `Nummer` aufsteigend.
- Gibt es nichts zu mahnen, kommt eine leere Ausgabe (kein Fehler, kein `$null`-Element).
- Die Eingabeobjekte werden nicht verändert.

## 2. `Get-Kundenbericht -MitOffen`

Der Schalter fügt jeder Berichtszeile am Ende die Spalte `Offen` hinzu: Summe der Bruttobeträge der unbezahlten
Rechnungen dieses Kunden (auch nicht überfällige), gerundet auf zwei Nachkommastellen, 0 wenn nichts offen ist.
Ohne den Schalter bleibt der Bericht exakt wie bisher (keine zusätzliche Spalte).
