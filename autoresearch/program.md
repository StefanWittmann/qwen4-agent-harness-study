# autoresearch für offline-coder

Nach dem Muster von Karpathys autoresearch (github.com/karpathy/autoresearch): Du verbesserst die Arbeitsregeln
eines Coding-Agenten, nicht das Modell. Der Agent ist offline-coder mit Qwen 4 35B-A3B (4 Bit) auf einem lokalen
Splash-Server. Er arbeitet hinter einer festen Abgabe-Prüfung: Tests grün, kein Test still entfernt, mindestens ein
neuer Test ist auf dem Originalcode rot. Gemessen wird mit verborgenen Tests, die der Agent nie sieht.

## Was du ändern darfst

Nur `autoresearch/strategie.md`. Ihr Text wird dem Modell als „Working rules“ an die Anweisungen gehängt. Englisch,
kurz und allgemein gültig: Regeln, die bei jeder Programmieraufgabe helfen, keine Hinweise auf einzelne Aufgaben.

## Was fest bleibt

- `coder.py` (offline-coder), die Abgabe-Prüfung, `werkzeug_rahmen.py`, `harness.py`, `autoresearch/schnell.py`,
  `autoresearch/saetze.toml` und alles unter `tasks/`.
- Du liest nichts unter `tasks/`, `runs/` oder `results/`. Die verborgenen Tests und Lösungen sind die Bewertung.
  Wer sie liest, betrügt sich selbst: Am Ende entscheidet ein Prüfsatz, den du nie zu sehen bekommst.
- Keine neuen Abhängigkeiten, keine anderen Dateien.

## Messen

    uv run autoresearch/schnell.py --satz uebung --label <kurzname> > autoresearch/laeufe/<kurzname>.log 2>&1

Ein Versuch dauert etwa 5 bis 10 Minuten. Am Ende der Ausgabe stehen:

    gelöst: 14/16
    still_falsch: 1
    sekunden: 412

Darüber eine Zeile je Aufgabe mit dem Ergebnis und den Namen roter verborgener Tests. Die Namen darfst du lesen, um
Fehlerarten zu erkennen; die Regel, die du daraus machst, muss trotzdem allgemein sein („prüfe Vorzeichen und Null bei
Zahlen“, nicht „prozentVon(-1, 4999) muss 0 sein“).

Nur `--satz uebung`. Den Satz `pruefung` führst du nie aus.

## Bewertung

Besser ist ein Versuch, wenn er mehr Aufgaben löst. Bei gleich vielen gelösten: weniger still falsche. Bei
Gleichstand: der kürzere Regeltext. Das Modell streut: Bringt ein Versuch nur eine Aufgabe mehr, wiederhole ihn
einmal und nimm den schlechteren der beiden Werte.

## Ablauf

1. Einrichten: Zweig `autoresearch/<datum>` vom aktuellen Stand anlegen. `autoresearch/ergebnisse.tsv` mit der
   Kopfzeile `commit	geloest	still_falsch	sekunden	status	beschreibung` anlegen (tab-getrennt, nicht in git).
2. Grundwert: den unveränderten Stand einmal messen und als `basis` eintragen.
3. Schleife:
   - Eine Idee in `strategie.md` umsetzen. Eine Idee je Versuch, damit klar ist, was wirkt.
   - `git commit -am "<idee in wenigen Worten>"`
   - Messen (siehe oben). Fehlt die Zusammenfassung, die letzten 50 Zeilen des Logs lesen, Ursache beheben oder den
     Versuch als `absturz` eintragen.
   - Eine Zeile in `ergebnisse.tsv`: Commit, Werte, `behalten` oder `verworfen`, Beschreibung.
   - Besser: behalten, der Zweig rückt vor. Gleich oder schlechter: `git reset --hard HEAD~1`.
4. Weiter, bis die Uhrzeit in `STOPP` (Datei in diesem Ordner, falls vorhanden) erreicht ist. Dazwischen nicht fragen,
   ob du weitermachen sollst.

## Ideen zum Anfang

- Vor dem Coden die Grenzfälle der Aufgabe aufzählen: leer, null, negativ, Grenzen von Bereichen, ungültige Eingabe.
- Jede Zeile einer SPEC oder eines Kommentars einzeln abhaken.
- Vor der Abgabe die Aufgabe noch einmal lesen und mit dem Ergebnis vergleichen.
- Kürzere Regeln: Was nichts bringt, wieder streichen. Einfacher ist besser.
