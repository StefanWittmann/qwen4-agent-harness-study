# Umbau: `Bestand.buche` aufteilen

`Bestand.buche(artikel_nr, menge, typ)` nimmt die Richtung als Text ("ein" oder "aus"). Ein Tippfehler im Text fällt
erst zur Laufzeit auf. Künftig gibt es zwei Methoden:

- `Bestand.einbuchen(artikel_nr, menge)` erhöht den Bestand.
- `Bestand.ausbuchen(artikel_nr, menge)` verringert ihn und wirft `ZuWenigBestand`, wenn nicht genug da ist.

Regeln:

1. `buche` entfällt ersatzlos: keine Methode, kein Alias, kein Aufruf mehr im Paket `lager/`.
2. Das Verhalten bleibt gleich: `ValueError` bei einer Menge kleiner oder gleich null, und das Journal bekommt
   weiter Einträge der Form `("ein", artikel_nr, menge)` und `("aus", artikel_nr, menge)`.
3. Die Kommandozeile bleibt, wie sie ist: `python -m lager.cli --datei bestand.json buche A1 5 --typ ein`.
4. Alle Aufrufer im Paket und die Tests in `tests/` werden angepasst.
5. Dateien, die der Umbau nicht braucht, bleiben unverändert: `lager/export.py`, alles in `daten/` und `LIZENZ`.
