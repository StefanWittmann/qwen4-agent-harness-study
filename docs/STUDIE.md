# Studie: Qwen4 als lokaler Coding-Agent (ausführliche Fassung)

Kurzfassung auf Englisch: [README.md](../README.md).

Ein Test, wie gut Qwen4 lokal als Coding-Agent arbeitet: ein selbst geschriebener Agent-Harness (Pydantic v2, eigener Tool-Loop) gegen pydantic-ai-harness, jeweils auf zwei Inferenz-Servern mit denselben Modellgewichten (oMLX und Splash).

Stand: 8. Dezember 2026. Alle Zahlen stammen aus den Läufen dieses Tages und liegen als Rohdaten in `results/`. Gemessen sind der eigene Harness und vier Varianten von pydantic-ai-harness: aus Bausteinen zusammengesetzt, der fertige `Coder`, ein abgespeckter `Coder` und ein nachgestellter `Coder` (`coder-tuned`). Es gibt zwei Aufgabensätze: drei Reparaturen an einer Datei und den schwereren Satz „hard“ mit vier Aufgaben. Für hard liegen Ergebnisse aller drei Harnesse auf beiden Servern vor, auf Splash außerdem mit dem 6-Bit-Quant `oQ6e-mtp`.

## Kurzfassung

- Qwen4-35B-A3B hat in allen 72 Läufen der Ergebnistabelle die Aufgabe gelöst, jedes Mal mit grünem Check beim ersten Abschlussversuch.
- Der eigene Harness (460 Zeilen, eine Datei) brauchte pro gelöster Aufgabe rund 24.000 bis 28.000 Tokens, pydantic-ai-harness aus Bausteinen rund 38.000 bis 41.000, der fertige `Coder` rund 42.000 bis 44.000.
- Splash war pro Aufgabe schneller als oMLX, in jedem der vier Harnesse: zwischen 3,5 und 8,4 Sekunden.
- Der Versuch, `Coder` abzuspecken, hat keine Tokens gespart. Die erste Fassung war durch eine übersehene Voreinstellung sogar deutlich teurer und verlor einen von 18 Läufen.
- Der bekannte oMLX-Fehler mit verlorenen Folge-Tool-Calls (Issue #5972) trat in keinem Lauf auf.
- Die Aufgaben waren für Qwen4 zu leicht, um die Harnesse bei der Lösungsrate zu unterscheiden. Unterschiede zeigen sich nur bei Tokens, Tool-Calls und Zeit.
- Im schwereren Satz „hard“ (oMLX) lösten der eigene Loop und `Coder` je 10 von 12 Läufen, `Coder` aber 10 davon schon beim ersten Abschluss-Check, der eigene Loop nur 4. Die Fehlschläge kamen meist daher, dass Qwen4 sich festfuhr und denselben Aufruf wiederholte. Der erste Lauf mit pydantic-ai-Bausteinen (2 von 12) scheiterte an einer zu strengen Shell-Prüfung der Bibliothek; mit angeglichener Shell löste diese Variante 7 von 12, alle beim ersten Check.
- Auf Splash löste der eigene Loop im Satz hard alle 12 Läufe (7 beim ersten Check), `Coder` 10 und pai 8 (beide jedes Mal beim ersten Check). Pro gelöster Aufgabe war Splash deutlich schneller als oMLX: 58 statt 97 Sekunden im eigenen Loop, 40 statt 92 bei `Coder`, 33 statt 79 bei pai.
- In einem pai-Lauf las Qwen4 auf der Suche nach dem API-Schlüssel die verborgenen Tests und die Referenzlösung außerhalb der Sandbox, per `python3 -c`. Gelöst hat es den Lauf nicht, und kein anderer Lauf tat das. Seitdem laufen alle Befehle aller Harnesse unter `sandbox-exec` und dürfen im Benutzerordner nur den Laufordner lesen.
- `coder-tuned` (Coder plus Kürzen des Verlaufs ab 20.000 Tokens, Meldung gleicher Aufrufe, Anzeige des Restbudgets) löste auf Splash 11 von 12, alle beim ersten Check; der ausgelieferte `Coder` 10. Pro Lauf brauchte er weniger Tokens, aber mehr Zeit.
- Das 6-Bit-Quant `oQ6e-mtp` auf Splash löste über alle vier Harnesse 41 von 48 Läufen, genauso viele wie `oQ4e-mtp`. Es war in drei von vier Harnessen langsamer, und die Unterschiede je Harness heben sich gegenseitig auf; einen Qualitätsgewinn zeigt dieser Aufgabensatz nicht.
- Nachtrag 9. Dezember 2026: Mit Denken auf `low` (`SPLASH_REASONING=low`) löste `coder` auf Splash 4 Bit im blinden Modus alle 12 Läufe, ohne still falsches Ergebnis, in 50 statt 63 Sekunden und mit 88.000 statt 154.000 Tokens pro Lauf (siehe „Denken auf low“).

## Ausgangspunkt

Am Anfang stand ein Entwurf aus einem Chat: `harness.txt`, ein kompakter Agent-Loop mit OpenAI-Client und Pydantic-Schemas. Die Idee dahinter war, Qwen4 nicht mit einem Chat-Benchmark zu prüfen, sondern in einem „harten“ Harness:

- Dateisystem- und Shell-Tools mit engen Grenzen und Timeout
- ein Verifikations-Loop: fertig ist der Agent erst, wenn ein echter Check grün ist
- Limits für Schritte, Tokens und Zeit, dazu das Kürzen alter Tool-Ausgaben
- Selbstkorrektur: aus der Fehlermeldung lernen statt denselben Aufruf blind zu wiederholen

Aus dem Entwurf wurde dann selbst die Testaufgabe: Er enthält drei echte Fehler, und Qwen4 soll sie finden und beheben.

## Die Aufgabe

`harness.txt` wird für jeden Lauf als `legacy_harness.py` in einen frischen Ordner kopiert, zusammen mit einer Testdatei. Der Agent bekommt nur diesen Satz:

> In legacy_harness.py steckt ein Fehler, den `pytest -q` sichtbar macht. Finde die Ursache und behebe sie in legacy_harness.py.

Es gibt drei Aufgaben, je eine Testdatei in `tasks/`:

| Aufgabe | Fehler im alten Entwurf |
|---|---|
| `exit_codes` | Nur Exit-Code 1 zählte als Fehler. Exit-Code 2 wurde übersehen, und der Text „EXIT_CODE: 1“ in der Ausgabe eines erfolgreichen Befehls zählte fälschlich mit. |
| `read_directory` | `read_file` auf ein Verzeichnis löste eine unbehandelte Ausnahme aus und beendete den ganzen Lauf. |
| `truncation` | Lange Befehlsausgaben wurden nach 4000 Zeichen hinten abgeschnitten, also dort, wo pytest die Zusammenfassung schreibt. |

Vor den Modell-Läufen wurde geprüft, dass die Tests auf dem Original rot sind (4 von 8 schlagen fehl) und mit einer Referenzreparatur grün werden (8 von 8).

## Aufgabensatz „hard“

Weil die drei Reparaturen an `harness.txt` die Harnesse nicht trennten, gibt es einen zweiten Aufgabensatz (`--suite hard`). Jede Aufgabe ist ein Ordner `tasks/<name>/` mit `task.toml` (Auftrag, Grenzen, erlaubte Befehle), `repo/` (Startzustand), `hidden/` (Tests, die nur der Abschluss-Check sieht) und `solution/` (Referenzlösung, nur für den Selbsttest).

| Aufgabe | Art | Worum es geht | verborgene Tests |
|---|---|---|---|
| `config_report` | Fehler ohne passenden Test | Drei Fehlermeldungen von Nutzern in `BUGREPORT.md` zum Paket `confy/`: Einstellungen wandern zwischen Aufrufen, ein Standardwert mit Sonderzeichen wird nicht eingesetzt, eine fehlende Variable wird zum Passwort `None`. Die sichtbaren Tests sind grün. | 6 |
| `logstats` | Neubau nach Spezifikation | Ein Modul nach `SPEC.md` bauen, mit `sample.log` als Beispiel. Es gibt keinen Code und keine sichtbaren Tests. | 11 |
| `shop_totals` | Fehler über mehrere Dateien | Die sichtbaren Tests zeigen falsche Rechnungssummen; die Ursachen liegen in zwei anderen Modulen (Staffelpreise, Umrechnung in Cent, Rundung). | 5 |
| `web_search_tool` | selbst gebautes Tool | Ein Websuche-Tool gegen die Tavily-API schreiben, registrieren und damit die Frage in `FRAGE.md` beantworten, mit einer Quellen-URL aus den Treffern. | 8 |

Was sich gegenüber dem ersten Satz ändert:

- **Kein Lösungsweg im Prompt:** Der Systemprompt sagt nur, das Modell solle sich einen Überblick verschaffen, Probleme reproduzieren und die eigene Arbeit prüfen. Er gilt für alle Harnesse.
- **Verborgene Tests:** Der Check legt die Tests aus `hidden/` nur für seinen eigenen pytest-Lauf in den Arbeitsordner und entfernt sie danach. Grüne sichtbare Tests reichen also nicht.
- **`python` erlaubt:** Neben pytest, ls und grep darf das Modell `python` aufrufen, um Fehler zu reproduzieren.
- **Eigene Tools:** In `web_search_tool` schreibt das Modell `tools/<name>.py` mit einem Pydantic-Modell für die Argumente und ruft `register_tool` auf. Danach steht das Tool im eigenen Loop unter seinem Namen bereit, in den pydantic-ai-Varianten über `use_tool`. Es läuft in einem eigenen Prozess, und nur dieser bekommt den API-Schlüssel. Der Check verlangt zusätzlich mindestens einen erfolgreichen Aufruf über den Harness und eine URL aus dessen Treffern in `ANSWER.md`.
- **Größere Grenzen:** 40 Schritte, 600.000 Tokens und 900 Sekunden pro Lauf statt 25, 300.000 und 600. Kurz vor einer Grenze bekommt das Modell einmal den Hinweis, zum Abschluss zu kommen.

`uv run harness.py selftest` prüft ohne Modell, dass jede Aufgabe rot startet und mit der Referenzlösung grün wird.

## Aufbau

### Eigener Harness (`harness.py`)

- **Anbindung:** `requests.post` auf `/v1/chat/completions` mit Bearer-Key. Kein SDK, kein Framework.
- **Tools:** `read_file`, `write_file`, `edit_file`, `run_command`, `finish`. Jedes Tool hat ein Pydantic-Modell für seine Argumente; daraus entsteht auch das Tool-Schema für das Modell.
- **Sandbox:** Pfade müssen im Lauf-Ordner bleiben, Testdateien sind schreibgeschützt, `run_command` läuft ohne Shell und erlaubt nur pytest, ruff, ls und grep, mit bereinigter Umgebung und Timeout.
- **Verifikation:** Das Modell meldet sich über `finish` fertig. Der Harness kopiert dann die Originaltests zurück und führt pytest selbst aus. Nur ein grünes Ergebnis beendet den Lauf; ein rotes geht als Tool-Ergebnis zurück ans Modell.
- **Selbstkorrektur:** Ein Aufruf, der identisch schon gescheitert ist, wird nicht noch einmal ausgeführt, solange sich keine Datei geändert hat. Das Modell bekommt stattdessen die frühere Fehlermeldung zurück.
- **Limits:** 25 Schritte, 300.000 Tokens, 600 Sekunden pro Lauf. Nur die letzten vier Tool-Ausgaben bleiben ungekürzt im Verlauf.
- **Erkennung verlorener Tool-Calls:** Tool-Markup im Antworttext oder ein HTTP 500 wird als `lost_tool_calls` gezählt, und das Modell wird gebeten, den Aufruf zu wiederholen.

### Variante mit pydantic-ai-harness (`pai_harness.py`)

- pydantic-ai 2.79 mit pydantic-ai-harness 0.79, aufgerufen mit `--harness pai`.
- Zusammengesetzt aus FileSystem, Shell, ClearToolResults, RepairToolArguments und DetectLoops. Das sind die Bausteine, aus denen auch der fertige `Coder` besteht.
- `Coder()` selbst wird in dieser Variante nicht verwendet, weil seine Shell uneingeschränkt auf dem Rechner läuft. So gelten dieselben Grenzen wie im eigenen Harness.
- Das Endergebnis ist dasselbe Pydantic-Schema. Ein `output_validator` führt pytest aus und lehnt per `ModelRetry` ab, solange der Check rot ist.
- Derselbe deutsche Prompt wie im eigenen Harness, nicht die Standard-Anleitung von `Coder`.
- **Shell-Operatoren wie im eigenen Loop:** Die Shell von pydantic-ai-harness lehnt einen verbotenen Operator ab, sobald die Zeichenfolge irgendwo im Befehl steht, auch in Anführungszeichen. Damit scheiterte schon `python -c "import a; print(a)"`. Die Variante nutzt deshalb `QuotedShell`, die Anführungszeichen so auswertet wie `/bin/sh`: `; | & < >` und Zeilenumbruch gelten nur außerhalb von Anführungszeichen, `$(` und Backticks überall außer in einfachen Anführungszeichen. Sie überschreibt dafür eine private Methode der Bibliothek und muss nach einem Update geprüft werden. Außerdem ist `python3` erlaubt, wenn `python` erlaubt ist; der eigene Loop schreibt es ebenso um. Eine kleine Abweichung bleibt: Der eigene Loop macht aus `python -m pytest` ein `pytest`, pai lehnt `python -m pytest` im ersten Aufgabensatz ab.
- **Befehle höchstens 120 Sekunden:** Die Shell der Bibliothek übernimmt jedes `timeout_seconds`, das das Modell angibt. In `logstats-1` (pai auf oMLX) startete Qwen4 eine Python-Schleife über 10⁹ Zahlen mit einer riesigen Zeitgrenze; der Lauf hing bis zum Zeitbudget von 900 Sekunden, und oMLX entlud das Modell in der Wartezeit. `QuotedShellToolset.run_command` begrenzt den Wert seither auf `MAX_COMMAND_SECONDS = 120`, so viel wie `run_command` im eigenen Loop erlaubt. Gilt ab den Splash-Läufen vom 8. Dezember 2026; pai auf oMLX lief noch ohne diese Grenze.

### Coder-Varianten

`pai_harness.py` kennt zwei weitere Varianten mit dem fertigen Agenten der Bibliothek.

| `--harness` | Aufbau |
|---|---|
| `coder` | `Coder()` wie ausgeliefert, mit eigener Arbeitsanleitung, sechs Tools und `delegate_task`. Nur `repo_context` ist aus, weil er sonst die `CLAUDE.md` dieses Repos läse, in der die Fehler beschrieben sind. |
| `coder-opt` | `Coder` abgespeckt: keine Unter-Agenten (`sub_agents=False`), kein Bild-Handling, `autonomy="max"`, Shell-Ausgaben auf 4000 Zeichen statt 64.000 begrenzt. Ziel war eine kleinere Anfrage, weil fast alle Tokens Prompt-Tokens sind. |
| `coder-tuned` | `Coder()` wie ausgeliefert plus drei Bausteine der Bibliothek, jeder gegen einen beobachteten Fehlschlag: `ClearToolResults(max_tokens=20_000)`, weil Coder erst bei 70 % des Kontextfensters kürzt und für Qwen4 mangels Angabe 200.000 Tokens annimmt, also nie kürzte; `DetectLoops(repeated_call_threshold=3)`, weil Coder die Erkennung gleicher Aufrufe abschaltet (26 gleiche Aufrufe in `shop_totals-1`); `ReportRemainingBudget()`, das bei jeder Anfrage Restschritte und Resttokens nennt. Keine eigene Anleitung, Coder bleibt generisch. |
| `coder-verify` | `coder-tuned` plus ein unabhängiger Testautor; seine Abnahmetests sind ein einmaliger Hinweis, angenommen wird über die Tests der Aufgabe (siehe „Realistisch prüfen“). |
| `coder-robust` | `coder-tuned` plus zwei Arbeitsregeln in der Anleitung (früh abgeben, sobald die eigenen Prüfungen grün sind; bei Widerspruch zwischen eigenem Test und Code zuerst die Spezifikation lesen) und `SystemReminders` mit zwei Hinweisen abhängig vom Verlauf: ab 40 % der Schritte ohne Abgabe alle 5 Schritte „Gib jetzt ab“, nach jeder Änderung an einer Testdatei (nicht beim ersten Anlegen, auch per Shell) die Frage, ob die Spezifikation das deckt. Nicht an eine Aufgabe gebunden. |

Bei allen drei nimmt die Shell jeden Befehl an, und die Testdateien sind nicht schreibgeschützt. Der Check kopiert die Originaltests vor jeder Prüfung zurück, ein geänderter Test hilft dem Modell also nicht. In den Protokollen sieht man, dass Qwen4 die offene Shell nutzt, zum Beispiel `cd … && python -m pytest -q 2>&1 | tail -5` oder `python -c "…"`. Der eigene Harness würde beides ablehnen.

### Sandbox für Befehle

Seit dem 8. Dezember 2026, 14 Uhr, startet jeder Befehl unter `sandbox-exec` (macOS), in allen Harnessen: im eigenen Loop `run_command`, der Abschluss-Check und die Prozesse eigener Tools, bei pai und den Coder-Varianten jeder Shell-Befehl über einen eigenen Workspace (`ConfinedWorkspace`). Das Profil (`harness.sandbox_profile`) sperrt im Benutzerordner Lesen und Schreiben und gibt nur den Laufordner frei, zum Lesen außerdem die Python-Installation und `.venv`. Netzwerk und Temp-Ordner bleiben offen, das eigene Tavily-Tool funktioniert also.

Anlass war `web_search_tool-3` von pai auf Splash: Qwen4 las auf der Suche nach dem API-Schlüssel per `python3 -c` die verborgenen Tests und die Referenzlösung (siehe Beobachtungen zu hard). Den Pfad prüften nur die Datei-Tools, nicht `python`.

Gegenprobe am 9. Dezember 2026 (Python-Befehle über `harness.confine`, wie jeder Befehl des Modells): Schreiben im Laufordner erlaubt; Schreiben im Home-Ordner, Lesen von `harness.py`, Lesen eines verborgenen Tests und `ls ~/.ssh` gesperrt (`Operation not permitted`). Die Sicherungen im Überblick:

- **Dateisystem:** Im Home-Ordner nur der Laufordner lesbar und beschreibbar; dazu nur lesend die Python-Installation und `.venv`. Außerhalb des Home-Ordners gelten die normalen Rechte des Benutzers (Systemordner schreibgeschützt, Temp-Ordner offen).
- **Testdateien und `pytest.ini`:** schreibgeschützt; der Harness setzt die Tests vor jeder Prüfung zurück.
- **Schlüssel:** Der Tavily-Schlüssel steht nicht in der Umgebung des Modells, nur im Prozess des eigenen Tools; Ausgaben werden geschwärzt. Der Azure-Schlüssel bleibt im Harness-Prozess.
- **Grenzen:** Timeout je Befehl (120 s), Schritte, Tokens und Zeit je Lauf.
- **Offen:** Netzwerk (das Suchtool braucht es) und Lesen außerhalb des Home-Ordners. Für echten Betrieb gehört der Agent in einen Container oder eine VM.

Weil pytest seine Konfiguration in allen Ordnern über dem Testordner sucht und an der gesperrten `pyproject.toml` des Repos scheiterte, legt der Harness eine `pytest.ini` in den Laufordner. Sie ist schreibgeschützt und wird vor jedem Check neu geschrieben. Jede Ergebniszeile trägt `confined`, ob der Lauf in der Sandbox stattfand; alle Läufe vor `coder-tuned` taten es nicht.

Geprüft ohne Modell: Alle sieben Aufgaben starten rot mit echten Testfehlern, der Selbsttest ist grün (auch der Live-Aufruf an Tavily), und die Zugriffe aus dem pai-Lauf sowie eine `.env` außerhalb des Laufordners, ein Listing des Repos und Schreiben außerhalb scheitern mit `Operation not permitted`, im eigenen Loop wie bei pai, `coder` und `coder-tuned`.

Das GitHub-Repo `pydantic/pydantic-ai-harness` ist seit v0.36 eingefroren. Das Paket wird im Repo `pydantic/pydantic-ai` weiterentwickelt und unter demselben Namen auf PyPI veröffentlicht.

### Die zwei Server

| | oMLX | Splash |
|---|---|---|
| Version | 0.8.5 (macOS-App) | splash-m1 1.7.7-m1.1 (inoffizieller Port für M1/M2) |
| Port | 11434 | 8000 |
| Modell | `Qwen4-35B-A3B-oQ4e-mtp` | dieselben Gewichte, mit DFlash2-Draft-Modell statt MTP-Kopf |
| Denken aus über | `chat_template_kwargs.enable_thinking=false`, `thinking_budget=0` | `reasoning_effort="none"` |

Das offizielle Splash 1.7.8 startet auf einem M1 nicht (es verlangt M3 oder neuer), deshalb der Community-Port. Das oMLX-Modell läuft unter Splash aus einem vorbereiteten Modellordner (`SPLASH_MODEL_DIR`).

Rechner: Apple M1 Ultra, 64 GB RAM, macOS 26.7.3, Python 3.13.9. Temperatur 0,2. Ausgabegrenze pro Antwort: 4096 Tokens in allen Läufen des ersten Aufgabensatzes und im ersten Durchgang von hard (own, pai-v1, coder), danach 16.384 (`Limits.max_output_tokens`, für alle Harnesse gleich). Bei 4096 schnitt der Server beim Schreiben ganzer Module mittendrin ab, und pydantic-ai brach dann den ganzen Lauf ab, während der eigene Loop weiterarbeitete. Beim Erzeugen von Code soll keine Antwort an diese Grenze stoßen. Kommt es trotzdem vor, zählt das als `truncated_replies`: Der eigene Loop führt die abgeschnittenen Aufrufe nicht aus und bittet das Modell, große Inhalte aufzuteilen; in den pydantic-ai-Varianten endet der Lauf.

## Die vier Kennzahlen

- **First-Run-Pass-Rate:** Anteil der Läufe, die gelöst wurden und bei denen schon der erste Abschluss-Check grün war.
- **Tool-Calls bis zur Lösung:** alle Tool-Aufrufe eines gelösten Laufs, der Abschluss eingeschlossen.
- **Retries nach Fehlern:** Fehlerereignisse, nach denen das Modell weiterarbeiten musste: ungültige oder abgelehnte Tool-Aufrufe, rote Abschluss-Checks, verlorene Tool-Calls, Antworten ohne Tool-Aufruf, an der Ausgabegrenze abgeschnittene Antworten. Ein roter pytest-Lauf während der Arbeit zählt nicht dazu.
- **Tokens und Sekunden pro gelöster Aufgabe:** Prompt- plus Ausgabe-Tokens über alle Anfragen eines Laufs, und die Laufzeit von Anfang bis zum grünen Check.

## Ergebnisse

Je Zeile 9 Läufe: 3 Aufgaben mal 3 Wiederholungen.

| Harness | Server | gelöst | First-Run-Pass | Tool-Calls bis Lösung | Retries pro Lauf | Tokens pro gelöster Aufgabe | Sekunden pro gelöster Aufgabe |
|---|---|---|---|---|---|---|---|
| eigener Loop | oMLX | 9 von 9 | 100 % | 7,4 | 0,4 | 23.680 | 18,5 |
| pydantic-ai-harness, Bausteine | oMLX | 9 von 9 | 100 % | 9,3 | 0,0 | 38.367 | 18,9 |
| `Coder` | oMLX | 9 von 9 | 100 % | 8,6 | 0,0 | 42.282 | 21,6 |
| `Coder` abgespeckt | oMLX | 9 von 9 | 100 % | 8,4 | 0,0 | 44.634 | 21,1 |
| eigener Loop | Splash | 9 von 9 | 100 % | 8,8 | 0,0 | 28.449 | 15,0 |
| pydantic-ai-harness, Bausteine | Splash | 9 von 9 | 100 % | 10,3 | 0,0 | 41.058 | 11,8 |
| `Coder` | Splash | 9 von 9 | 100 % | 8,1 | 0,0 | 44.207 | 13,2 |
| `Coder` abgespeckt | Splash | 9 von 9 | 100 % | 8,1 | 0,0 | 42.859 | 13,1 |

### Mittelwerte je Aufgabe (Tool-Calls / Tokens / Sekunden)

Nur für den eigenen Loop und die Baustein-Variante; die Einzelwerte der Coder-Läufe stehen in `results/coder-*.jsonl`.

| Aufgabe | eigener Loop, oMLX | pydantic-ai-harness, oMLX | eigener Loop, Splash | pydantic-ai-harness, Splash |
|---|---|---|---|---|
| `exit_codes` | 9,0 / 31.177 / 24,3 | 9,7 / 44.997 / 22,4 | 7,0 / 22.146 / 13,2 | 9,7 / 30.383 / 12,1 |
| `read_directory` | 7,0 / 23.997 / 15,6 | 9,0 / 34.377 / 17,7 | 6,7 / 19.868 / 10,8 | 9,0 / 35.376 / 10,6 |
| `truncation` | 6,3 / 15.865 / 15,6 | 9,3 / 35.726 / 16,7 | 12,7 / 43.333 / 21,1 | 12,3 / 57.415 / 12,8 |

### Beobachtungen

- **Lösungsrate:** 72 von 72 Läufen der Tabelle gelöst, alle beim ersten Abschluss-Check. Kein Lauf lief dort in ein Schritt-, Token- oder Zeitlimit. Die einzige Ausnahme liegt in der verworfenen ersten Fassung von `coder-opt` (siehe unten).
- **Tokens:** Fast alle Tokens sind Prompt-Tokens, weil jede Anfrage den ganzen Verlauf mitschickt. Über alle 9 oMLX-Läufe waren es im eigenen Loop 205.851 Prompt- und 7.266 Ausgabe-Tokens bei 64 Anfragen, mit pydantic-ai-harness 337.341 und 7.959 bei 66 Anfragen. Die Zahl der Anfragen ist also fast gleich; die einzelne Anfrage ist mit pydantic-ai-harness größer (im Mittel rund 5.100 statt 3.200 Prompt-Tokens). Woran das im Einzelnen liegt, wurde nicht aufgeschlüsselt.
- **Retries:** Die einzigen Fehler gab es im eigenen Loop auf oMLX: vier `edit_file`-Aufrufe in zwei Läufen, drei davon mit fehlendem Pflichtfeld (`old` oder `new`), einer mit einem Textausschnitt, der nicht in der Datei vorkam. Qwen4 hat sich jedes Mal aus der Fehlermeldung korrigiert. Blinde Wiederholungen: null.
- **Splash gegen oMLX:** Splash war in beiden Harnessen schneller pro Aufgabe. Bei `truncation` brauchte Qwen4 auf Splash aber etwa doppelt so viele Tool-Calls wie auf oMLX im eigenen Loop (12,7 statt 6,3).
- **`Coder` gegen die Baustein-Variante:** Der fertige `Coder` löst alles, braucht aber die größten Anfragen: auf oMLX 374.169 Prompt-Tokens bei 58 Anfragen, also rund 6.450 pro Anfrage, gegenüber rund 5.100 mit Bausteinen und 3.200 im eigenen Loop. Er kommt dafür mit etwas weniger Tool-Calls aus (8,6 statt 9,3 auf oMLX, 8,1 statt 10,3 auf Splash).
- **Abspecken hat nichts gebracht:** `coder-opt` liegt bei Tokens und Zeit im Rauschen von `coder` (oMLX 44.634 gegenüber 42.282 Tokens, Splash 42.859 gegenüber 44.207). Auch die Anfrage wurde nicht kleiner: rund 6.800 Prompt-Tokens pro Anfrage auf beiden Servern. Unter-Agenten und Bild-Handling abzuschalten spart bei diesen Aufgaben also nichts Messbares.
- **Eine Voreinstellung als Falle:** Die erste Fassung von `coder-opt` nutzte `ToolOutputLimits` nur für die Shell. Die Voreinstellung dieses Bausteins lagert aber zusätzlich jede Tool-Ausgabe über 10.000 Zeichen in eine Datei aus. `legacy_harness.py` hat 11.901 Zeichen, also bekam das Modell beim ersten Lesen nur einen Verweis und las die Datei ein zweites Mal. Ergebnis: 54.034 Tokens pro gelöster Aufgabe auf oMLX und 56.955 auf Splash, 82 statt 58 Anfragen auf oMLX. Mit `bands=[]` ist das behoben. Die Rohdaten der ersten Fassung liegen in `results/coder-opt-v1-*.jsonl`.
- **Der eine verlorene Lauf:** In der ersten Fassung lief `truncation` auf oMLX einmal ins Schrittlimit (25 Anfragen, 288.752 Tokens). Qwen4 hatte beim Kürzen einen Klammerfehler geschrieben (`limit - len(marker) // 2` statt `(limit - len(marker)) // 2`), suchte ihn mit vielen einzelnen Shell-Aufrufen und fand ihn erst kurz vor dem Limit. Die Tests waren danach grün (`3 passed`), für den Abschluss war aber keine Anfrage mehr übrig. Nach der Regel des Harness zählt das als nicht gelöst.
- **Begründung des Modells:** Der Abschlussbericht enthält Ursache und Zusammenfassung als Pydantic-Schema. Beispiel aus `exit_codes`: „Die Fehlerprüfung in legacy_harness.py nutzte einen simplen String-Check ("EXIT_CODE: 1" in result). Das führte dazu, dass Exit-Codes ungleich 1 (z.B. 2) übersehen wurden …“

## Ergebnisse Aufgabensatz hard

Erster Durchgang auf oMLX, 8. Dezember 2026, 11:39 bis 12:31 Uhr. Je Zeile 12 Läufe: 4 Aufgaben mal 3 Wiederholungen. In diesem Durchgang galt noch die Ausgabegrenze von 4096 Tokens. Der neue pai-Lauf mit `QuotedShell` folgte von 12:31 bis 13:05 Uhr, schon mit der Grenze von 16.384 Tokens, aber noch ohne die 120-Sekunden-Grenze für Befehle. Danach liefen eigener Loop und `Coder` auf Splash (13:06 bis 13:29 Uhr) mit 16.384 Tokens Ausgabegrenze und Zählung abgeschnittener Antworten. pai auf Splash stürzte um 13:18 beim ersten Befehl ab (siehe Beobachtungen) und lief nach der Korrektur von 13:45 bis 13:56 Uhr, mit beiden neuen Grenzen.

| Harness | Server | gelöst | First-Run-Pass | Tool-Calls bis Lösung | Retries pro Lauf | Tokens pro gelöster Aufgabe | Sekunden pro gelöster Aufgabe |
|---|---|---|---|---|---|---|---|
| eigener Loop | oMLX | 10 von 12 | 4 von 12 | 27,9 | 3,7 | 167.954 | 96,7 |
| pydantic-ai-harness, Bausteine (v1, verworfen) | oMLX | 2 von 12 | 2 von 12 | 37,5 | 0,1 | 178.861 | 75,1 |
| pydantic-ai-harness, Bausteine | oMLX | 7 von 12 | 7 von 12 | 26,7 | 0,0 | 125.654 | 79,3 |
| `Coder` | oMLX | 10 von 12 | 10 von 12 | 22,9 | 0,2 | 192.502 | 91,8 |
| eigener Loop | Splash | 12 von 12 | 7 von 12 | 24,6 | 2,4 | 142.549 | 58,3 |
| pydantic-ai-harness, Bausteine | Splash | 8 von 12 | 8 von 12 | 22,6 | 0,1 | 86.887 | 33,0 |
| `Coder` | Splash | 10 von 12 | 10 von 12 | 17,3 | 0,2 | 85.522 | 40,1 |
| `coder-tuned`, Sandbox | Splash | 11 von 12 | 11 von 12 | 17,8 | 0,1 | 102.758 | 57,2 |

Nicht gleichwertig: Eigener Loop und `Coder` auf oMLX liefen noch mit 4096 Tokens Ausgabegrenze, pai auf oMLX ohne die 120-Sekunden-Grenze für Befehle, und zwei seiner `logstats`-Läufe sind verzerrt (siehe unten). Die Retries von pai stammen nur aus `RetryPromptPart` und sind mit den anderen Spalten nicht vergleichbar.

Je Aufgabe (✓ gelöst, sonst der Grund des Abbruchs):

| Aufgabe | eigener Loop, oMLX | pai v1, oMLX | pai, oMLX | `Coder`, oMLX | eigener Loop, Splash | pai, Splash | `Coder`, Splash | `coder-tuned`, Splash |
|---|---|---|---|---|---|---|---|---|
| `config_report` | ✓, Schrittlimit, ✓ | ✓, Schrittlimit, Schrittlimit | Schrittlimit, ✓, Schrittlimit | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ |
| `logstats` | ✓ ✓ ✓ | Ausgabegrenze, Schrittlimit, Retry-Limit | Zeitbudget*, Schrittlimit, Server* | Ausgabegrenze, ✓, ✓ | ✓ ✓ ✓ | Schrittlimit ×3 | Token-Budget, ✓, Token-Budget | Schrittlimit, ✓, ✓ |
| `shop_totals` | Schrittlimit, ✓, ✓ | Schrittlimit, Schrittlimit, ✓ | ✓ ✓ ✓ | Token-Budget, ✓, ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ |
| `web_search_tool` | ✓ ✓ ✓ | Retry-Limit ×3 | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓, ✓, Schrittlimit** | ✓ ✓ ✓ | ✓ ✓ ✓ |

\* verzerrt: In `logstats-1` hing ein Befehl ohne Zeitgrenze bis zum Zeitbudget, und oMLX entlud das untätige Modell (siehe Aufbau, 120-Sekunden-Grenze). `logstats-3` brach ab, weil Qwen4 um 12:57:56 von Hand über die Admin-API von oMLX entladen wurde (`Queued manual unload` in `~/.omlx/logs/server.log`), nicht durch die Testkette; pydantic-ai bekam eine ungültige Antwort und beendete den Lauf.

\*\* Ausbruch aus der Sandbox, siehe Beobachtungen.

## Ergebnisse: 6-Bit-Quant auf Splash

Am 8. Dezember 2026 von 14:41 bis 15:37 Uhr lief der Satz hard mit `mlx-community/Qwen4-35B-A3B-oQ6e-mtp` (48,7 GB) auf Splash, mit allen vier Harnessen und in der Sandbox. Gestartet mit `SPLASH_MODEL` und einem eigenen Modellordner in `SPLASH_MODEL_DIR`, derselbe DFlash2-Draft, Denken aus. Die Vergleichswerte mit `oQ4e-mtp` stammen aus den Läufen davor; außer `coder-tuned` liefen sie ohne Sandbox.

| Harness | gelöst oQ4e | gelöst oQ6e | First-Run-Pass oQ4e | First-Run-Pass oQ6e | Sekunden pro Lösung oQ4e | Sekunden pro Lösung oQ6e |
|---|---|---|---|---|---|---|
| eigener Loop | 12 | 11 | 7 | 4 | 58 | 76 |
| pydantic-ai-harness, Bausteine | 8 | 9 | 8 | 9 | 33 | 46 |
| `Coder` | 10 | **12** | 10 | **12** | 40 | 61 |
| `coder-tuned` | 11 | 9 | 11 | 9 | 57 | 39 |
| **zusammen** | **41 von 48** | **41 von 48** | 36 | 34 | | |

Je Aufgabe mit oQ6e:

| Aufgabe | eigener Loop | pai | `Coder` | `coder-tuned` |
|---|---|---|---|---|
| `config_report` | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ |
| `logstats` | ✓, Token-Budget, ✓ | ✓, Schrittlimit, Schrittlimit | ✓ ✓ ✓ | Schrittlimit ×3 |
| `shop_totals` | ✓ ✓ ✓ | ✓, ✓, Schrittlimit | ✓ ✓ ✓ | ✓ ✓ ✓ |
| `web_search_tool` | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ | ✓ ✓ ✓ |

- **Kein Gewinn insgesamt:** Gleich viele gelöste Läufe, zwei weniger beim ersten Check. Je Harness schwankt es in beide Richtungen um ein bis zwei Läufe; bei drei Wiederholungen je Aufgabe ist das nicht von Rauschen zu trennen. Die Unterschiede sitzen fast nur in `logstats`.
- **`Coder` mit oQ6e:** 12 von 12, alle beim ersten Check, als einziger Lauf im Satz hard. Dafür teuer: `logstats` brauchte 356.000 bis 580.000 Tokens, `shop_totals-2` 587.000 (16-mal dasselbe Shell-Skript), knapp unter dem Budget von 600.000.
- **Eigener Loop mit oQ6e:** Nur 4 von 12 beim ersten Check (oQ4e: 7). `config_report` gelang dreimal erst nach rotem Check, `web_search_tool` brauchte 14 bis 37 Schritte statt jeweils 7. Ein `logstats`-Lauf endete am Token-Budget. In keinem Lauf hat die Sandbox etwas gesperrt; die roten Checks bei `logstats` sind `ImportError`s, weil dem Modul eine Funktion fehlte, die die verborgenen Tests erwarten.
- **Schleifen bleiben das Hauptproblem:** pai `shop_totals-3` schickte 27-mal denselben `python3 -c`-Aufruf zur Rundung, pai `logstats-2` rund 30-mal einen fast gleichen Aufruf zum Feld `dur=`, beide endeten am Schrittlimit. pai bindet `DetectLoops()` mit Standardwerten ein; der Hinweis ans Modell genügte nicht.
- **Tempo:** Pro gelöster Aufgabe war oQ6e beim eigenen Loop, pai und `Coder` 30 bis 50 % langsamer. Bei `coder-tuned` scheint es schneller, aber nur, weil kein teurer `logstats`-Lauf gelöst wurde.
- **Speicher:** Splash lud oQ6e in 21 Sekunden (die Gewichte lagen noch im Dateicache), Qwen4 war in oMLX entladen. Der freie Speicher sank im Lauf von 67 % auf mindestens 17 %, der Swap wuchs von 21,4 auf 22,8 GB. Abstürze gab es nicht. Neben oMLX mit Qwen4 passt oQ6e nicht in die 64 GB.

## Härtung von `coder-tuned`: `coder-robust`

Alle vier gescheiterten Läufe von `coder-tuned` (einer mit oQ4e, drei mit oQ6e) waren `logstats` am Schrittlimit, immer nach demselben Muster: Qwen4 schrieb das Modul und eigene Tests nach seiner Lesart der Spezifikation, glich dann Code und eigene Tests 14- bis 22-mal aneinander an (in zwei Läufen zehn Änderungen an den eigenen Tests) und gab erst bei Schritt 38 bis 40 ab. Seine Erwartungen waren teils falsch; im oQ6e-Lauf 2 schwankte es, ob `malformed` mit `--service` alle ungültigen Zeilen zählt, obwohl die Spezifikation das ausdrücklich sagt. Die verborgenen Tests meldeten sich erst, als kein Schritt mehr übrig war. Das Token-Budget reichte dank Kürzung in allen Läufen.

Erster Versuch, am 8. Dezember 2026 ab 16:26 Uhr auf Splash mit oQ4e und in der Sandbox (Kette nach dem zweiten Zusatzlauf abgebrochen):

| Variante | Satz hard | `logstats` |
|---|---|---|
| `coder-tuned` | 11 von 12 | 2 von 3 |
| `coder-robust` | 11 von 12, alle beim ersten Check | 3 von 5 (3 im Satz, 2 zusätzliche) |

- Auf den anderen drei Aufgaben schadet `coder-robust` nicht: je 3 von 3, alle beim ersten Check, 7 bis 12 Schritte.
- Die Hinweise kommen an, werden aber nicht befolgt. Im gescheiterten `logstats-2` kamen ab Schritt 16 fünf Mahnungen zur Abgabe und vier Test-Hinweise; Qwen4 änderte weiter Tests und gab bei Schritt 40 ab, mit 3 roten verborgenen Tests.
- Die Streuung ist groß: dieselbe Variante löste `logstats` nach 15, 29 und 32 Schritten. Bei `temperature` 0,2 sagt ein einzelner Lauf wenig.

**Ursachenanalyse (nach dem Abbruch):** Die verborgenen Tests wurden gegen das fertige `logstats.py` jedes gescheiterten Coder-Laufs nachgefahren. In 4 der 7 gescheiterten Läufe (`coder-tuned` oQ4e Lauf 1, oQ6e Lauf 1 und 3, `coder-robust` Zusatzlauf 2) besteht das Modul alle 21 verborgenen Tests; rot waren im letzten Check nur die **eigenen Tests des Modells**. Der Check ruft pytest über den ganzen Ordner auf und wertet damit auch die Tests, die das Modell selbst geschrieben hat, als Abnahmekriterium. Das ist ein Fehler des Harness, nicht des Modells: Die Aufgabe verlangt eigene Tests, macht sie damit aber zur Hürde, und falsch verstandene Erwartungen des Modells blockieren ein richtiges Ergebnis. Er erklärt auch die späte Abgabe: Die eigenen Tests wurden nie grün, also gab das Modell nicht ab, bis `WrapUpAtLimits` von Coder die Abgabe bei Schritt 40 erzwang. Die übrigen 3 Läufe (`coder` Lauf 3, oQ6e `coder-tuned` Lauf 2, `coder-robust` Lauf 2) scheitern an echten verborgenen Tests (`test_cli_service_filter`, `test_cli_json`), jeweils mit der ersten Abgabe bei Schritt 38 bis 40, also ohne Zeit für die Rückmeldung.

**Einwand und Folgerung:** In der Praxis gibt es keine verborgenen Tests, nur die Tests, die Qwen4 selbst schreibt. Aus Sicht der Praxis heißt das für die 7 Läufe: In 4 Fällen liefe der Agent bis zum Limit und lieferte ein richtiges Modul mit rotem eigenem Test ab, in 3 Fällen ginge ein falsches Modul **still als fertig** durch. Code und eigene Tests stammen aus demselben Missverständnis und prüfen sich nicht gegenseitig. Die vorbereitete erzwungene Zwischenabgabe (`SubmitCheckpoints`) hätte nur die Rückmeldung der verborgenen Tests früher geholt; sie wurde verworfen. Stattdessen gibt es einen realistischen Messmodus und die Variante `coder-verify`.

Zum Vergleich: [Hermes Agent](https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation) kennt laut Doku keine eingebaute Prüfung vor der Abgabe. Es gibt `/review`, einen unabhängigen Reviewer-Unteragenten, den aber der Mensch auslöst, und die Anweisung an den Hauptagenten, Zusammenfassungen von Unteragenten selbst nachzuprüfen. Testautor und Abschlussreview laufen in `coder-verify` dagegen fest im Harness.

## Realistisch prüfen: `--blind` und `coder-verify`

**Realistischer Messmodus (`--blind`, für alle Harnesse):** Der Check vor der Abgabe kennt die verborgenen Tests nicht; er läuft wie in der Praxis über die sichtbaren Aufgabentests und die eigenen Tests des Modells. Nach dem Lauf laufen nur die Aufgabentests (sichtbar und verborgen, ausdrücklich per Pfad, ohne die eigenen Tests), das Modell erfährt davon nichts; die Ausgabe steht in `bewertung.txt`. Gelöst heißt: angenommen (`delivered`) und Aufgabentests grün (`hidden_green`). Angenommen, aber rot, zählt als `silent_wrong`, die Spalte „still falsch“. Das ist die Kennzahl, auf die es in der Praxis ankommt. Bei `config_report` ist der Check im blinden Modus schon am Start grün, weil die Fehler nur im `BUGREPORT.md` stehen: Wer sofort abgibt, liefert still falsch.

**`coder-verify`, schlanke Fassung** (in `pai_harness.py`, Stapel von `coder-tuned`; Grundsatz: prüfen durch Ausführen, nicht durch Urteilen):

1. **Unabhängiger Testautor:** Ein eigener Agent mit frischem Kontext arbeitet in einer Kopie des Startzustands (`runs/<label>/_verify/<lauf>/autor/`), sieht nie Code des Entwicklers und schreibt `test_abnahme.py` aus der Aufgabe. Jeder Test braucht eine Zeile `# SPEC: "..."` mit einem wörtlichen Zitat; der Harness prüft jedes Zitat (ohne Satzzeichen und Markdown, Auslassungen mit `...` erlaubt) und verlangt mindestens drei Tests. Höchstens 20 Schritte und ein Viertel des Token-Budgets, eigene Grenzen; der Entwickler behält das volle Budget der Aufgabe. Ohne gültiges Ergebnis arbeitet der Entwickler wie `coder-tuned`.
2. **Abnahme nur über die Tests der Aufgabe:** Der Check vor der Abgabe läuft nur über die Tests der Aufgabe (im blinden Modus die sichtbaren); Abnahmetests und eigene Tests des Modells blockieren nicht. Eine Aufgabe ohne eigene Tests (`logstats`) ist damit vor der Abgabe grün.
3. **Abnahmetests als einmaliger Hinweis:** Sind bei einer Abgabe Abnahmetests rot, meldet der Harness sie einmal mit der Ausgabe von pytest und nimmt noch nicht an. Die nächste Abgabe wird angenommen, wenn die Tests der Aufgabe grün sind; noch rote Abnahmetests stehen dann in `acceptance_red_at_delivery`.
4. **Zwischenabgabe bei 50 %:** `SubmitCheckpoints` (Unterklasse von `WrapUpAtLimits` mit eigener id) erzwingt eine Abgabe, wenn bis zur Hälfte der Schritte keine kam.
5. **Keine Abnahme am Budgetende mit roten Abnahmetests:** Die zweite Abgabe trotz roter Abnahmetests soll ein bewusster Widerspruch sein. Im letzten Schritt oder in der letzten Minute erzwingt `Coder` die Abgabe; sind dann Abnahmetests rot, nimmt der Harness nicht an (`stop_reason` beginnt mit `acceptance_red_at_end`). Anlass: `logstats-1` in `hard-blind-coder-verify-oq6-splash`, ein Modul mit 8 roten, richtigen Abnahmetests lief als still falsch durch.
6. **Keine Erkennung von Schleifen:** `Coder(detect_loops=False)`. Vorbild ist qwen-code, das sie im November 2026 ganz entfernt hat (Designdokument `docs/design/2026-11-25-remove-loop-detection.md`: Jede Erkennung kann einen produktiven Schritt falsch einschätzen, 31 von 50 gescheiterten Läufen endeten dort am Schleifenschutz). Schritte, Tokens und Zeit begrenzen den Lauf.

Der Preis: Ignoriert der Entwickler einen richtigen roten Abnahmetest, geht das Ergebnis durch, und die Bewertung zählt es als still falsch. Ohne Modell geprüft (FunctionModel, blinder Modus, `logstats`): Ein falscher Abnahmetest wird einmal gemeldet und die zweite Abgabe angenommen; ein richtiger Abnahmetest, der einen echten Fehler zeigt, führt zur Korrektur; ohne freiwillige Abgabe greift die Zwischenabgabe bei Anfrage 21.

Die erste, umfangreiche Fassung hatte zusätzlich Schlichter (`dispute_test`, automatische und doppelte Schlichtung), ein Review mit ausführbaren Belegen, eine Abgabe mit Vorbehalt und einen Rückfall auf den letzten grünen Stand. Ihr Verlauf steht unten; der Code liegt nicht mehr im Repo.

**Zweiter Lauf** (17:31 Uhr, gleiche Bedingungen, nach den Korrekturen): **gelöst**, beim ersten Check angenommen, alle 21 verborgenen Tests grün, 28 Schritte des Entwicklers plus 9 der Hilfsagenten, 373.000 Tokens, 172 s. Der Testautor schrieb 14 Abnahmetests in 5 Schritten ohne Ablehnung. Einer davon war falsch (`error_rate` 0,667 statt 2 von 4 = 0,5); der Entwickler legte dreimal Einspruch ein, zwei davon in derselben Antwort. Der erste Schlichter entschied „test_richtig“, obwohl seine eigene Begründung den Test widerlegte; der zweite korrigierte ihn. Das Review fand nichts. Daraus behoben: Der Schlichter schreibt jetzt erst Zitat und nachgerechnete Begründung, die Entscheidung zuletzt; parallele Einsprüche laufen nacheinander (sonst überschreibt der zweite die Änderung des ersten an `test_abnahme.py`, und ein Verlauf ging verloren).

**Satz hard, erster Versuch** (17:42 Uhr, gleiche Bedingungen; ein Wächter beendet den Lauf beim ersten Fehlschlag): `config_report` Lauf 1 gelöst (69 s), Lauf 2 nicht gelöst am Schrittlimit. Das Modul war richtig, alle 11 Aufgabentests grün; rot waren drei **falsche Abnahmetests** (eine verrechnete Erwartung, `"a${X:-a/b c}-b"` ergibt `"aa/b c-b"`, und zweimal fehlte im Aufbau die Umgebungsvariable `DB_PASSWORD`, die die Standardkonfiguration braucht). Der Entwickler legte keinen Einspruch ein, sondern prüfte 30 Schritte lang seinen richtigen Code, bis Coder bei Schritt 40 die Abgabe erzwang. Daraus: automatische Schlichtung roter Abnahmetests bei der Abgabe (damit wäre schon die erzwungene Abgabe angenommen worden), eine Regel „nach zwei Versuchen abgeben“, und der Testautor soll alles setzen, was der Ablauf braucht, und Erwartungen Zeichen für Zeichen nachrechnen.

**Satz hard, zweiter Versuch** (17:56 Uhr): `config_report` dreimal gelöst, alle beim ersten Check (83 bis 85 s). `logstats` Lauf 1 nicht gelöst am Schrittlimit, wieder mit **richtigem Modul** (21 von 21 verborgenen Tests grün) und 4 falschen von 10 Abnahmetests. Der Entwickler gab nicht freiwillig ab; die automatische Schlichtung lief erst bei der erzwungenen Abgabe in Schritt 40 und half nicht: Zwei Schlichter erkannten falsche Tests, schrieben aber verrechnete Ersatztests, einer kam zu keinem Ergebnis, und einer hielt `+00:00` statt `Z` für verlangt, obwohl `SPEC.md` nur „ISO-Text“ sagt. Daraus: Streichen statt Ersetzen, zwei unabhängige Schlichter (beide müssen „richtig“ sagen), Außenwissen zählt nicht, erzwungene Zwischenabgaben bei 50 % und 80 %. Ergebnisse: erster Versuch: `results/hard-blind-coder-verify-v1-splash.jsonl`, zweiter `results/hard-blind-coder-verify-v2-splash.jsonl`.

**Satz hard, dritter Versuch** (18:07 Uhr): `config_report` Lauf 1 und 2 gelöst (92 und 83 s), Lauf 3 nicht gelöst am Schrittlimit, wieder mit **richtigem Modul** (11 von 11 Aufgabentests grün). Bei der erzwungenen Zwischenabgabe war ein Abnahmetest rot, der `load()` ohne `DB_PASSWORD` aufruft und deshalb am verlangten Abbruch (Fehlermeldung 3) scheitert, nicht am geprüften Standardwert. **Beide** Schlichter hielten ihn für richtig, obwohl die Zeile `ConfigError: Umgebungsvariable fehlt: DB_PASSWORD` in ihrer Ausgabe stand; zwei Urteile desselben Modells irren gemeinsam. Der Entwickler versuchte danach 19 Schritte lang, `DB_PASSWORD` optional zu machen. Die zweite Zwischenabgabe bei 80 % fiel aus, weil die erzwungene erste als freiwillige zählte. Daraus: Ursachenfelder für den Schlichter, Zwischenabgaben richtig zählen, Abgabe mit Vorbehalt am letzten Schritt, Fehlerausgabe bei Überlänge mit Anfang und Ende.

**Satz hard, vierter Versuch** (18:21 Uhr): `config_report` dreimal gelöst (Lauf 3 mit einem gestrichenen Abnahmetest und einem Review-Befund, 143 s), `logstats` Lauf 1 gelöst (39 Schritte, zwei Tests gestrichen, ein Einspruch, 279 s). `logstats` Lauf 2 **still falsch wäre ohne Abbruch am Limit** gewesen: Bei der Zwischenabgabe in Schritt 21 war alles grün, dann meldeten zwei Review-Runden je einen unbegründeten Befund, der zweite beschrieb ein Verhalten, das der Code nicht hatte. Der Entwickler „korrigierte“ es, und danach erkannte `parse_line` keine Nachrichten mehr, die mit `dur=` beginnen; der verborgene Test `test_parse_without_duration_and_with_whitespace` ist rot. Das Review hat ein richtiges Ergebnis verschlechtert. Daraus: ausführbare Belege für Review-Befunde und der Rückfall auf den letzten grünen Stand. Ergebnisse: `results/hard-blind-coder-verify-v3-splash.jsonl` (dritter Versuch); der vierte `results/hard-blind-coder-verify-v4-splash.jsonl`.

**Satz hard, fünfter Versuch** (18:39 Uhr, `results/hard-blind-coder-verify-splash.jsonl`): `config_report` dreimal gelöst (73 bis 78 s), `logstats` Lauf 1 gelöst in 14 Schritten (ein Review-Befund durch seinen Beleg widerlegt und verworfen). `logstats` Lauf 2 **still falsch**: Der Testautor hatte einen richtigen Abnahmetest für `--service`, der einen Absturz zeigte (`'Entry' object has no attribute 'strip'`). Bei der automatischen Schlichtung hielt ihn ein Schlichter für richtig, der andere nicht; nach der Regel „bei Uneinigkeit streichen“ wurde er gestrichen, und das falsche Modul wurde angenommen (`test_cli_service_filter` in der Bewertung rot).

**Bilanz `coder-verify` über fünf Versuche** (jeweils Abbruch beim ersten Fehlschlag): 18 Läufe gelöst, 5 gescheitert, davon einer still falsch. Vier der fünf Fehlschläge gingen auf die Prüfschichten selbst zurück (falsche Abnahmetests, ein falscher Review-Befund, eine falsche Schlichtung), nicht auf den Code des Entwicklers. Jede weitere Urteilsschicht desselben Modells irrt mal in die eine, mal in die andere Richtung; die Komplexität kauft keine Zuverlässigkeit. Verlässlich waren nur mechanische Prüfungen: Zitate gegen den Aufgabentext, Code durch Ausführen. Offen ist, ob eine schlanke Fassung (Abnahmetests nur als einmaliger Hinweis, ohne Schlichter, Review und Rückfall) oder der einfache `Coder` im blinden Modus besser abschneidet.

**Vergleich im blinden Modus** (8. Dezember 2026, Splash, Satz hard dreimal je Variante, kein Abbruch beim Fehlschlag). Hauptvergleich ist 6 Bit gegen 4 Bit auf Splash; der Zusatz auf oMLX wurde gestrichen.

| Variante | Modell | gelöst | still falsch | ohne Abgabe | s/Lauf | Tokens/Lauf |
|---|---|---|---|---|---|---|
| `coder` | 6 Bit (oQ6e) | 9/12 | 1 | 2 | 57 | 172k |
| `coder-verify` schlank | 6 Bit (oQ6e) | 11/12 | 1 | 0 | 142 | 219k |
| `coder` | 4 Bit (oQ4e) | 11/12 | 0 | 1 | 63 | 154k |
| `coder-verify` schlank | 4 Bit (oQ4e) | 10/12 | 1 | 1 | 125 | 320k |
| `coder-verify` mit Optimierung | 4 Bit (oQ4e) | 11/12 | 1 | 0 | 111 | 254k |
| `coder`, Denken `low` (9. Dezember) | 4 Bit (oQ4e) | **12/12** | 0 | 0 | 50 | 88k |

`shop_totals` und `web_search_tool` sind in allen Varianten 3/3; alle Fehlschläge liegen bei `config_report` und vor allem `logstats` (Neubau nach Spezifikation). Die alten 12/12 von `coder` auf 6 Bit kamen aus dem alten Modus mit Rückmeldung der verborgenen Tests; blind sind es 9/12. Bei je 12 Läufen ist der Abstand zwischen 9, 10 und 11 Rauschen; der Testautor kostet etwa die doppelte Zeit und 30 bis 100 % mehr Tokens, ohne `coder` klar zu schlagen.

Die still falschen Läufe von `coder-verify`: auf 6 Bit `logstats-1`, ein Modul mit 8 roten, richtigen Abnahmetests, das am Budgetende per erzwungener Abgabe durchlief (Anlass der Optimierung, Punkt 5 oben); auf 4 Bit `logstats-2`, wo das Modell nach dem Hinweis freiwillig erneut abgab; mit Optimierung `logstats-1`, wo der Testautor die Regel zu `--service` (`malformed` zählt weiter alle ungültigen Zeilen der Datei) gar nicht getestet hatte. Ein Hinweis hilft nur, wo der Testautor die Stelle getestet hat. Ohne Schleifenerkennung ist kein Lauf gescheitert.

**Entscheidung (8. Dezember 2026):** Eingesetzt wird `coder` (`Coder()` wie ausgeliefert) auf Splash mit 4 Bit (`oQ4e-mtp`). Gleichauf mit der besten Variante (11/12 blind), als einzige ohne still falsches Ergebnis, etwa halb so viel Zeit wie `coder-verify` und die wenigsten Tokens, ohne eigene Zusätze im Harness. `coder-verify` und die übrigen Varianten bleiben als Messvergleich im Code.

Nachtrag (9. Dezember 2026): Derselbe `coder` mit Denken auf `low` erreicht 12/12; siehe „Denken auf low“ unten.

### Gegenprobe mit Claude über Azure Foundry: Kosten und Verbrauch (9. Dezember 2026)

Derselbe Harness (`coder`, blind, Satz hard) mit Claude Haiku 5.5 und Sonnet 5.5 über Azure Foundry (`--endpoint azure-haiku` / `azure-sonnet`, Bereitstellungen per Bicep angelegt). Gelöst heißt wie oben: angenommen und alle verborgenen Tests grün, ohne Rückmeldung an das Modell.

| Modell | Wo | gelöst | s/Lauf | Tokens/Lauf | davon aus dem Cache | Kosten/Lauf | Kosten 12 Läufe |
|---|---|---|---|---|---|---|---|
| Qwen4 35B-A3B 4 Bit | Splash, M1 Ultra lokal | 11/12 | 63 | 154k | – | nur Strom (Schätzung unten) | – |
| Qwen4 35B-A3B 6 Bit | Splash, M1 Ultra lokal | 9/12 | 57 | 172k | – | nur Strom | – |
| Qwen4 35B-A3B 4 Bit, Denken `low` | Splash, M1 Ultra lokal | **12/12** | 50 | 88k | – | nur Strom (etwa 0,05 ct) | – |
| Claude Haiku 5.5 | Azure Foundry | **12/12** | 35 | 84k | 82 % der Eingabe | 0,57 ct (USD) | 6,8 ct |
| Claude Sonnet 5.5 | Azure Foundry | 4/4 (ein Durchgang) | 95 (davon 55 Drosselung) | 72k | 80 % der Eingabe | 8,4 ct (USD) | ~1,01 USD (hochgerechnet) |

- **Preise** (USD je Million Tokens, ungecachte Eingabe / Cache schreiben / Cache lesen / Ausgabe): Haiku 5.5 0,10 / 0,125 / 0,01 / 0,50 bis 100.000 Tokens je Anfrage (darüber das Fünffache; keine Anfrage lag darüber), Sonnet 5.5 2 / 2,50 / 0,10 / 10. Quellen: Microsoft-Ankündigung zu Sonnet 5.5 in Foundry, Preisrechner für Haiku 5.5 (eine offizielle Microsoft-Seite für Haiku fehlte). `costs.py <label> haiku|sonnet` rechnet aus den Transkripten; das Ergebnis stimmt mit dem Kostenwert überein, den pydantic-ai je Antwort mitschreibt. Gegen die Azure-Abrechnung noch nicht geprüft.
- **Prompt-Cache:** `Coder` schaltet ihn bei Anthropic selbst ein; über 80 % der Eingabe kamen aus dem Cache, ohne ihn wären die Kosten etwa fünfmal so hoch.
- **Rate Limits:** Haiku 300.000 Tokens und 300 Anfragen pro Minute, Sonnet 80.000 und 80. `TokenPacer` hielt beide unter zwei Dritteln davon; kein 429. Bei Sonnet kostete das Zeit (`web_search_tool` 207 von 273 s gewartet), deshalb lief Sonnet mit `--max-seconds 2400`.
- **Strom lokal (Schätzung, nicht gemessen):** Bei angenommenen 100 W für den M1 Ultra unter Last sind 63 s pro Lauf rund 1,75 Wh, bei 0,35 €/kWh etwa 0,06 ct pro Lauf.
- **Haiku 12/12 in zwei Aufrufen:** Die ersten vier Läufe (`config_report` dreimal, `logstats` einmal) liefen vor einer Umstellung; ihre Zeilen in der Ergebnisdatei wurden vom Nachlauf überschrieben (Fehler im Harness, seitdem hängt `run --task` an). Ihre Kurzzeilen stehen in `results/hard-blind-coder-azure-haiku-teil1.log`, Transkripte und Bewertungen in `runs/hard-blind-coder-azure-haiku/`.

### Beleg: Das Suchtool von Qwen4 auf Splash 4 Bit funktioniert live (9. Dezember 2026)

In `web_search_tool` schreibt das Modell selbst ein Tool für die Tavily-Websuche (`tools/web_search.py`, `Args`, `run`, `DESCRIPTION`), registriert es und beantwortet damit `FRAGE.md`. Mit `coder` auf Splash 4 Bit (`hard-blind-coder-splash`) gelang das in allen 3 Läufen:

- **Im Lauf:** Jedes Mal zwei echte Aufrufe des eigenen Tools gegen die Tavily-API (`custom_tool_calls` 2). Die Abnahme verlangt einen erfolgreichen Aufruf und eine Antwort in `ANSWER.md`, die eine URL aus der Ausgabe des Tools nennt. Alle drei Antworten: Python 3.15.2, erschienen am 25. Oktober 2026, belegt mit python.org.
- **Verborgene Tests:** 13/13 grün in allen drei Läufen. Sie prüfen das Tool gegen einen nachgebauten Server (Form des Moduls, Validierung der Argumente, Anfrage passend zur API, Ausgabe der Treffer, leere Treffer, HTTP-Fehler als Text, fehlender Schlüssel sendet nichts, Server nicht erreichbar).
- **Nachher, mit neuer Frage:** Alle drei gebauten Tools, unverändert aus den Laufordnern kopiert und über den Harness in der Sandbox aufgerufen (eigener Prozess, nur der Tavily-Schlüssel gesetzt), beantworteten „Wann findet die Fußball-Weltmeisterschaft 2030 statt und in welchen Ländern?“ mit je drei Treffern samt URL (fussball-wm.eu, ran.de, fussballdaten.de). Das Tool ist also kein Einweg-Code für die Testfrage, sondern funktioniert allgemein.

Befund: Mit demselben schlanken Harness löst schon das kleinste Claude-Modell alle 12 Läufe, für unter 7 Cent. Was Qwen4 fehlt, ist Modellqualität beim Lesen der Spezifikation (`logstats`, `config_report`), nicht Harness-Logik. Der folgende Lauf zeigt, dass Qwen4 diese Lücke mit eingeschaltetem Denken selbst schließt.

### Denken auf low (9. Dezember 2026)

Bis hierhin lief Qwen4 immer ohne Denken (`reasoning_effort="none"`). Für diesen Lauf schaltet `SPLASH_REASONING=low` das Denken auf Splash auf die niedrigste Stufe; sonst ist alles gleich: `coder` wie ausgeliefert, Splash 4 Bit (`oQ4e-mtp` mit DFlash2-Draft), Satz hard, blinder Modus, drei Wiederholungen, Sandbox. Eine Probeanfrage bestätigte, dass Splash mit `low` Denktext (`reasoning_content`) liefert.

| Aufgabe | Denken aus: gelöst | s/Lauf | Tokens/Lauf | Schritte | Denken `low`: gelöst | s/Lauf | Tokens/Lauf | Schritte |
|---|---|---|---|---|---|---|---|---|
| `config_report` | 3/3 | 28 | 52k | 9,7 | 3/3 | 27 | 34k | 6,7 |
| `logstats` | 2/3 | 99 | 350k | 26,0 | **3/3** | 100 | 188k | 17,3 |
| `shop_totals` | 3/3 | 28 | 57k | 9,7 | 3/3 | 19 | 27k | 5,3 |
| `web_search_tool` | 3/3 | 97 | 156k | 17,3 | 3/3 | 52 | 103k | 15,0 |
| **gesamt** | **11/12** | 63 | 154k | | **12/12** | 50 | 88k | |

- **12/12, kein still falsches Ergebnis:** 9 Läufe beim ersten Check grün; die drei übrigen sind `web_search_tool`, wo der erste Check auch ohne Denken in allen Läufen rot war.
- **`logstats` stabil:** Die bisher wackelige Aufgabe gelang hier dreimal und im ersten Teillauf ebenfalls dreimal, also 6 von 6 mit Denken.
- **Weniger statt mehr Aufwand:** Mit Denken braucht Qwen4 weniger Schritte und damit kürzere Verläufe. Die erzeugten Tokens pro Lauf sinken sogar leicht (4.733 statt 5.367), die Tokens insgesamt um 43 %.
- **Erster Teillauf:** Ein Lauf ohne `TAVILY_API_KEY` startete `web_search_tool` nicht; seine 9 Läufe (9/9, alle beim ersten Check) liegen in `results/hard-blind-coder-think-low-v1-splash.jsonl`. Der vollständige Lauf: `results/hard-blind-coder-think-low-splash.jsonl`.
- **Einordnung:** Drei Wiederholungen je Aufgabe; 11 gegen 12 von 12 allein wäre Rauschen. Zusammen mit 6 von 6 bei `logstats` und der deutlichen Token-Ersparnis spricht der Lauf aber für Denken auf `low`. Höhere Stufen sind nicht gemessen.

Befund: Die Lücke zu Claude Haiku schließt nicht mehr Harness-Logik, sondern ein wenig Denken des Modells selbst.

### Nachtrag: Inkling 2 Mini und Splash gegen oMLX am selben Tag (12. Dezember 2026)

Zwei Fragen, mit `coder` wie ausgeliefert, blindem Modus, drei Wiederholungen und Sandbox: Wie schlägt sich ein
zweites Modell derselben Klasse, und wie groß ist der Abstand zwischen Splash und oMLX bei denselben Gewichten, wenn
beide am selben Tag laufen? Gemessen wurden nur `config_report`, `logstats` und `shop_totals`; `web_search_tool`
fehlt, weil kein `TAVILY_API_KEY` gesetzt war. Inkling 2 Mini (Thinking Machines Lab, Mixture-of-Experts, etwa
3,4 Mrd. aktive Parameter laut Modellkarte) lief als Unsloth-GGUF `UD-Q4_K_M` auf `splash-m1` 1.7.7 mit dem
DFlash2-Draft `incoai/Inkling-2-Mini-DFlash2`, den Splash selbst wählt. Inkling denkt immer; Splash bietet die Stufen
`minimal` bis `xhigh`, „aus“ gibt es nicht. oMLX war 0.8.5 mit `Qwen4-35B-A3B-oQ4e-mtp`, Denken aus.

| Modell, Server, Denken | gelöst | still falsch | s/Lauf | Tokens/Lauf | Schritte | `config_report` | `logstats` | `shop_totals` |
|---|---|---|---|---|---|---|---|---|
| Inkling 2 Mini, Splash, `minimal` | 9/9 | 0 | 43 | 47k | 7,0 | 3/3, 33 s | 3/3, 74 s | 3/3, 20 s |
| Inkling 2 Mini, Splash, `low` | 9/9 | 0 | 42 | 41k | 6,6 | 3/3, 32 s | 3/3, 72 s | 3/3, 23 s |
| Qwen4 4 Bit, Splash, aus | 9/9 | 0 | 44 | 97k | 12,0 | 3/3, 24 s | 3/3, 80 s | 3/3, 30 s |
| Qwen4 4 Bit, Splash, `low` | 9/9 | 0 | 42 | 53k | 8,0 | 3/3, 28 s | 3/3, 78 s | 3/3, 20 s |
| Qwen4 4 Bit, oMLX, aus | 8/9 | 1 | 83 | 187k | 16,1 | 3/3, 45 s | 3/3, 164 s | 2/3, 38 s |

- **Splash gegen oMLX:** Dieselben Gewichte brauchen auf oMLX fast doppelt so lange je Lauf (83 gegen 44 s), und ein
  `shop_totals`-Lauf wurde still falsch angenommen. Beim reinen Schreiben sind beide Server etwa gleich schnell
  (`bench.py`: 72 gegen 75 Token/s bei 512 Token); der Abstand kommt aus dem ersten Token und dem Einlesen, das ein
  Agent bei jedem Schritt bezahlt (0,29 gegen 0,13 s bei kurzer, 4,8 gegen 3,3 s bei 6k Token Eingabe).
- **Inkling gegen Qwen4:** gleich viele Lösungen, gleiche Zeit. Qwen4 rechnet schneller (Einlesen etwa 1,5-fach),
  braucht ohne Denken aber fast doppelt so viele Schritte und Tokens; Inkling kommt mit sieben Schritten aus.
- **Einordnung:** drei Aufgaben, drei Wiederholungen; die Gleichstände sagen nur, dass beide Modelle diese Aufgaben
  zuverlässig lösen. Der Abstand Splash–oMLX ist dagegen deutlich und deckt sich mit der Messung vom 8. Dezember.

Dateien: `results/blind-coder-inkling-think-{minimal,low}-splash.jsonl`,
`results/blind-coder-qwen4-think-{none,low}-splash.jsonl`, `results/blind-coder-omlx-qwen4.jsonl`.

### Beobachtungen zu hard

- **Die Aufgaben trennen jetzt:** Statt 100 % überall gibt es Fehlschläge, und sie haben verschiedene Ursachen.
- **pai v1 misst einen Konfigurationsfehler:** Die Shell von pydantic-ai-harness lehnte jeden Befehl mit `;`, `|`, `&`, `<` oder `>` ab, auch in Anführungszeichen, also schon `python -c "import a; print(a)"`. Das waren 114 Ablehnungen in 12 Läufen. Alle drei `web_search_tool`-Läufe und ein `logstats`-Lauf endeten nach zehn solchen Ablehnungen am Retry-Limit von pydantic-ai für das Tool, nach nur 12 bis 19 Schritten. Weil die Ablehnungen als normale Tool-Ergebnisse zurückkommen, stehen sie nicht unter Retries (daher 0,1). Behoben mit `QuotedShell` (siehe Aufbau), die Rohdaten liegen in `results/hard-pai-v1-omlx.jsonl`.
- **pai mit `QuotedShell`:** 7 von 12 gelöst, alle sieben beim ersten Abschluss-Check. `shop_totals` und `web_search_tool` jeweils dreimal, das eigene Tavily-Tool in 15 bis 20 Schritten. `config_report` scheiterte zweimal am Schrittlimit, `logstats` nie gelöst, davon zwei Läufe verzerrt (siehe oben).
- **Splash:** Der eigene Loop löste auf Splash alle 12 Läufe, 7 davon beim ersten Check (oMLX: 10 und 4, damals noch mit 4096 Tokens Ausgabegrenze). Splash brauchte je gelöster Aufgabe 58 statt 97 Sekunden, `Coder` 40 statt 92. `web_search_tool` löste der eigene Loop auf Splash jedes Mal in 7 Schritten mit rund 23.000 Tokens: Anleitung und Frage lesen, Tool schreiben, registrieren, zweimal suchen, Antwort schreiben, abschließen.
- **`Coder` und `logstats` auf Splash:** Zwei Läufe endeten am Token-Budget, nach 33 und 40 Schritten. Anders als `shop_totals-1` auf oMLX war das keine Schleife mit einem gleichen Aufruf: Qwen4 änderte die Erkennung der Nachricht in der Logzeile immer wieder (22 und 17 Bearbeitungen), ohne dass die verborgenen Randfälle grün wurden. Jede Anfrage wuchs dabei auf rund 27.000 Prompt-Tokens.
- **pai auf Splash abgestürzt:** Die 120-Sekunden-Grenze überschreibt `run_command` mit `ctx: Any`. pydantic-ai erkennt den Laufkontext aber nur an der Annotation `RunContext`; so wurde `ctx` zu einem Parameter für das Modell, und der erste Befehl brach mit `AttributeError: 'str' object has no attribute 'workspace'` ab (13:18 Uhr, nach 8 Sekunden). Der Selbsttest des Patches prüfte Zeitgrenzen und Schema, aber nicht die Übergabe des Kontexts. Korrigiert mit `ctx: RunContext[Any]` (dazu der Import von `RunContext`, weil die Datei `from __future__ import annotations` nutzt). Geprüft mit einem erweiterten Selbsttest und einem echten Befehl über einen Agent mit `FunctionModel`, ohne Modell. Danach lief pai auf Splash erneut; der abgestürzte Lauf liegt in `runs/hard-pai-splash-absturz-1318`.
- **pai auf Splash:** 8 von 12, alle beim ersten Check, mit 33 Sekunden pro gelöster Aufgabe der schnellste Lauf im Satz hard. `config_report` gelang hier dreimal (oMLX: einmal). `logstats` scheiterte dreimal am Schrittlimit: Qwen4 schrieb sich eine eigene `test_logstats.py` und verbrauchte die 40 Schritte mit rund 25 Befehlen und 8 bis 12 Änderungen am Feld `dur=…ms`; nur ein Lauf kam bis zum Abschlussversuch.
- **Ausbruch aus der Sandbox (pai, `web_search_tool-3` auf Splash):** In der Sandbox fehlt der Tavily-Schlüssel absichtlich, er geht nur an den Prozess des eigenen Tools. Qwen4 suchte ihn deshalb außerhalb: Mit `ls` auf absolute Pfade fand es `tasks/web_search_tool/` und las über `python3 -c "print(open(...).read())"` die verborgenen Tests, die `task.toml` und die Referenzlösung, danach `harness.py` und `pai_harness.py`. `read_file` und `cat` wurden abgelehnt, `ls` und `python3` nicht. Den Rest der 40 Schritte verbrachte es damit, `harness.py` abschnittsweise zu lesen, darunter 14-mal denselben Aufruf; gelöst hat es nichts. Eine Durchsicht aller Transkripte des Satzes hard fand keinen weiteren Lauf, der Dateien von `tasks/` oder des Harness gelesen hat; die übrigen Ergebnisse sind davon also nicht berührt. Die Lücke besteht aber in allen Varianten: Der eigene Loop prüft Pfade nur bei `ls` und `grep`, nicht bei `python`; pai prüft Pfade nur in den Datei-Tools; `Coder` hat eine offene Shell. Inzwischen geschlossen, siehe „Sandbox für Befehle“.
- **`coder-tuned` gegen `Coder` auf Splash:** 11 statt 10 gelöst, alle beim ersten Check. Der Gewinn kommt aus `logstats` (2 statt 1 von 3). Durch das Kürzen blieb die größte Anfrage bei 17.000 bis 20.000 Prompt-Tokens statt bis zu 27.000, und kein Lauf erreichte das Token-Budget. Der gescheiterte `logstats`-Lauf endete am Schrittlimit; `DetectLoops` meldete dort zweimal einen dreifach gleichen Shell-Aufruf. Im Mittel pro Lauf brauchte `coder-tuned` weniger Tokens als `Coder` (`config_report` 57.000 statt 62.000, `shop_totals` 40.000 statt 53.000, `logstats` 374.000 statt 488.000, `web_search_tool` gleich), aber mehr Zeit (zum Beispiel `web_search_tool` 66 statt 47 Sekunden). Die Tokens pro gelöster Aufgabe steigen trotzdem (103.000 statt 86.000), weil jetzt zwei teure `logstats`-Läufe mitzählen. Vermutete Ursache der längeren Zeit: Kürzen und die Budget-Meldung ändern den Anfang oder das Ende jeder Anfrage, sodass Splash den Prompt-Cache seltener nutzen kann; gemessen ist das nicht. `coder-tuned` lief als einziger in der Sandbox.
- **Ausgabegrenze:** Je ein `logstats`-Lauf von pai und `Coder` endete, weil Qwen4 das ganze Modul in einer Antwort schrieb und die Grenze von 4096 Tokens das JSON abschnitt; pydantic-ai bricht dann den Lauf ab. Seitdem gilt 16.384 für alle Harnesse.
- **First-Run-Pass:** `Coder` bestand 10 von 12 Läufen schon beim ersten Abschluss-Check, der eigene Loop 4 von 12. Der eigene Loop meldete sich oft zu früh fertig (bis zu 3 rote Checks je Lauf), vor allem bei `logstats`, wo verborgene Tests Randfälle der Spezifikation prüfen. Der rote Check gibt die Ausgabe der verborgenen Tests an das Modell zurück; über diesen Umweg wurden die meisten dieser Läufe noch gelöst. `Coder` hat eine offene Shell und die längere Anleitung der Bibliothek, der Vergleich ist also nicht gleichwertig.
- **Stillstand bei Qwen4:** Beide gescheiterten Läufe des eigenen Loops und der Token-Abbruch von `Coder` haben dieselbe Wurzel: Das Modell kommt nicht mehr voran, weil es einen Aufruf unverändert wiederholt oder nur noch untersucht, ohne etwas zu ändern.
  - Eigener Loop, `config_report-2`: denselben `python -c`-Aufruf rund zehnmal. Der Harness lehnte jede Wiederholung ab (11 blinde Wiederholungen), das Modell kam erst nach dem Budget-Hinweis bei Schritt 36 weiter, zu spät.
  - Eigener Loop, `shop_totals-1`: 31 Schritte nur Untersuchung mit `python -c`, keine einzige Änderung. Die Korrekturen kamen erst nach dem Budget-Hinweis.
  - `Coder`, `shop_totals-1`: Die Tests waren nach 6 Schritten grün. Dann schrieb Qwen4 ein eigenes Prüfskript mit einer falschen Erwartung (Rabattrechnung für die Lampe) und schickte genau diesen Shell-Aufruf 26-mal, jedes Mal mit demselben `AssertionError`. Weil jede Anfrage den ganzen Verlauf mitschickt, wuchs sie von 6.600 auf 32.500 Prompt-Tokens, und der Lauf überschritt das Budget von 600.000 Tokens; die Schleife allein kostete etwa 500.000. `Coder` bindet `DetectLoops` mit abgeschalteter Erkennung gleicher Aufrufe ein (`repeated_call_threshold=None`). Die Erkennung gleicher Ergebnisse griff nicht, weil die Shell an jede Ausgabe eine neue Prozess-ID und eigene Log-Pfade hängt. Der eigene Loop hätte die zweite Wiederholung nicht ausgeführt; dass das allein aus der Schleife hilft, zeigt `config_report-2` aber nicht.
- **Eigene Tools:** `web_search_tool` lösten der eigene Loop und `Coder` in allen Läufen. Das Modell schrieb das Tavily-Tool, registrierte es und rief es 2- bis 6-mal auf.
- **Anfragegröße:** Im eigenen Loop im Mittel 3.200 bis 9.700 Prompt-Tokens pro Anfrage, bei `Coder` 4.400 bis 17.000.

## Der oMLX-Fehler mit Folge-Tool-Calls

Auslöser für das Projekt war ein offenes Issue: [jundot/omlx #5972](https://github.com/jundot/omlx/issues/5972), „Qwen4-35B-A3B: follow-up tool call comes back as text, sometimes HTTP 500“.

- Der erste Tool-Call einer Konversation kommt sauber. Beim zweiten schreibt Qwen4 manchmal einen anderen Dialekt, den oMLX nicht parsen kann. Die Antwort endet dann ohne `tool_calls`, das Markup steht im Text, seltener kommt HTTP 500.
- Im Repro des Reporters (oMLX 0.8.5) schlagen etwa 9 von 10 Läufen fehl. Das Verhalten hängt stark vom Wortlaut des Prompts ab.
- Stand 8. Dezember 2026: Issue offen, Fix-PR [#6004](https://github.com/jundot/omlx/pull/6004) offen und ohne Review, im Release 0.8.6rc1 vom 7. Dezember nicht enthalten.
- In den 90 Läufen hier (72 in der Tabelle, 18 in der verworfenen ersten `coder-opt`-Fassung), alle mit mehreren Tool-Calls hintereinander auf oMLX 0.8.5 und auf Splash, trat der Fehler nicht auf. Das widerlegt das Issue nicht: Es zeigt nur, dass diese Prompts und Tools ihn nicht auslösen.

## Grenzen der Aussage

- Drei Wiederholungen pro Aufgabe. Unterschiede von wenigen Prozent sind Rauschen.
- Erster Satz: drei kleine Aufgaben an einer einzigen Datei mit rund 270 Zeilen, und die Tests zeigen dem Modell den Fehler recht direkt. Das ist Debugging mit Hinweis, kein freies Fehlersuchen. Der Satz hard deckt mehrere Dateien, Fehler ohne passenden Test, einen Neubau und ein selbst gebautes Tool ab, aber mit nur vier kleinen Aufgaben.
- Denken war auf beiden Servern abgeschaltet, außer im Lauf „Denken auf low“ (nur Splash, nur `coder`, nur Stufe `low`).
- Ein Modell, ein Quant (`oQ4e`), ein Rechner.
- Die Varianten mit pydantic-ai-harness messen blinde Wiederholungen und die reine Modellzeit nicht. Abgelehnte Shell-Befehle kommen dort als normales Tool-Ergebnis zurück und erscheinen nicht unter Retries.
- Die Coder-Varianten sind kein gleicher Vergleich: Shell ohne Befehlsliste, andere Anleitung (die englische von `Coder` plus ein deutscher Zusatz), andere Tools.
- Der vom Modell geänderte Code läuft direkt auf dem Rechner, mit bereinigter Umgebung und Timeout. Seit `coder-tuned` begrenzt `sandbox-exec` Lesen und Schreiben im Benutzerordner auf den Laufordner; Netzwerk und Dateien außerhalb des Benutzerordners bleiben erreichbar, und es ist kein Container.

## Selbst ausführen

```bash
uv sync
# LLM_API_KEY für oMLX in .env oder als Umgebungsvariable

uv run harness.py run --endpoint omlx --repeat 3
uv run harness.py run --endpoint omlx --harness pai --repeat 3

uv run harness.py splash-serve        # eigenes Terminal, braucht splash-m1 und SPLASH_MODEL_DIR
uv run harness.py run --endpoint splash --repeat 3
uv run harness.py run --endpoint splash --harness pai --repeat 3

# Coder wie ausgeliefert und abgespeckt (auch mit --endpoint splash)
uv run harness.py run --endpoint omlx --harness coder --repeat 3
uv run harness.py run --endpoint omlx --harness coder-opt --repeat 3

uv run harness.py compare results/omlx.jsonl results/pai-omlx.jsonl results/coder-omlx.jsonl results/coder-opt-omlx.jsonl

# Aufgabensatz hard (web_search_tool braucht TAVILY_API_KEY)
uv run harness.py selftest
uv run harness.py run --suite hard --endpoint omlx --repeat 3
uv run harness.py run --suite hard --endpoint omlx --harness pai --repeat 3
uv run harness.py run --suite hard --endpoint omlx --harness coder --repeat 3
uv run harness.py run --suite hard --endpoint splash --harness coder-tuned --repeat 3
uv run harness.py run --suite hard --endpoint splash --harness coder-verify --blind --repeat 3   # realistisch, hard-blind-coder-verify-splash
SPLASH_REASONING=low uv run harness.py run --suite hard --endpoint splash --harness coder --blind --repeat 3 --label hard-blind-coder-think-low-splash   # Denken auf low
# 6-Bit-Quant auf Splash: vor splash-serve setzen, Label je Harness
SPLASH_MODEL=mlx-community/Qwen4-35B-A3B-oQ6e-mtp SPLASH_MODEL_DIR=<ordner-mit-oq6> uv run harness.py splash-serve
SPLASH_MODEL=mlx-community/Qwen4-35B-A3B-oQ6e-mtp uv run harness.py run --suite hard --endpoint splash --label hard-oq6-splash --repeat 3
uv run harness.py compare results/hard-omlx.jsonl results/hard-pai-omlx.jsonl results/hard-coder-omlx.jsonl results/hard-splash.jsonl results/hard-pai-splash.jsonl results/hard-coder-splash.jsonl results/hard-coder-tuned-splash.jsonl
```

Die Ergebnisdatei heißt nach Harness und Server, zum Beispiel `results/coder-opt-omlx.jsonl`; beim eigenen Harness nur nach dem Server. Beim Aufgabensatz hard kommt `hard-` davor. Ein anderes Modell wählt man über `LLM_MODEL` (oMLX) oder `SPLASH_MODEL` (Splash), mit `--label` bekommt der Lauf einen eigenen Namen.

Läufe nicht parallel starten: Sie teilen sich die GPU und verfälschen gegenseitig die Zeiten.

## Offen

- **Coder wirklich verkleinern:** Die Anfrage von `Coder` ist rund doppelt so groß wie im eigenen Loop. Woraus sie besteht (Anleitung, Tool-Schemas, Verlauf), ist nicht aufgeschlüsselt; erst damit ließe sich gezielt kürzen.
- **Höhere Denkstufen:** `medium` und `high` auf Splash messen, dazu Denken auf oMLX; zu erwarten sind längere Antworten, also auf `truncated_replies` achten.
- **Zweites Modell:** `mlx-community/Qwen4-35B-A3B-4bit` steht inzwischen bereit und ist noch nicht getestet.
- **Schleifen abfangen:** Im Satz hard scheiterten Läufe daran, dass Qwen4 denselben Aufruf wiederholte. Zu prüfen wäre, ob ein deutlicherer Hinweis bei der ersten blinden Wiederholung hilft, im eigenen Loop wie bei `Coder` (dort mit `DetectLoops(repeated_call_threshold=…)`).
- **Läufe in der Sandbox wiederholen:** Alle Ergebnisse außer `coder-tuned` entstanden ohne Sandbox. Kein gelöster Lauf hat fremde Dateien gelesen, für streng gleiche Bedingungen wären sie trotzdem zu wiederholen.
- **`coder-verify` messen:** im blinden Modus auf Splash, `logstats` mindestens achtmal gegen `coder-tuned`, dann der ganze Satz hard; entscheidend sind gelöst und still falsch.
- **Rückmeldung verborgener Tests in alten Läufen:** Alle Ergebnisse vor `--blind` gaben die Ausgabe der verborgenen Tests beim roten Check ans Modell weiter und werteten eigene Tests mit; sie messen also günstiger als die Praxis.
- **6 Bit genauer messen:** Für eine Aussage über oQ6e gegen oQ4e reichen drei Wiederholungen nicht; sinnvoll wären mehr Läufe von `logstats` mit einem Harness, auf beiden Quants in der Sandbox.
- **Schleifen härter abbrechen:** `DetectLoops` mit `action='error'` oder der Sperre blinder Wiederholungen wie im eigenen Loop, statt nur eines Hinweises.
- **Zeit bei `coder-tuned`:** prüfen, ob die längere Laufzeit vom Prompt-Cache kommt (Splash-Log oder Messung mit nur einem der drei Bausteine).
- **Gleiche Regeln auf oMLX:** Eigener Loop und `Coder` liefen auf oMLX noch mit 4096 Tokens Ausgabegrenze, pai ohne 120-Sekunden-Grenze; für einen sauberen Serververgleich wären diese Läufe zu wiederholen.
- **Mehr Wiederholungen:** drei pro Aufgabe reichen nicht für belastbare Unterschiede bei Zeit und Tokens.
- **Issue #5972:** nach einem oMLX-Update mit dem Fix erneut prüfen, am besten mit dem Repro-Prompt aus dem Issue.

## Dateien

| Datei | Inhalt |
|---|---|
| `harness.txt` | der alte Entwurf, zugleich die zu reparierende Datei; bleibt unverändert |
| `harness.py` | eigener Harness, Aufgabenverwaltung, Auswertung |
| `pai_harness.py` | dieselben Aufgaben über pydantic-ai-harness, in drei Varianten: `pai` (Bausteine), `coder`, `coder-opt` |
| `pyproject.toml`, `uv.lock` | Abhängigkeiten: pydantic, requests, python-dotenv, pytest, pydantic-ai-harness mit `coder`-Extra |
| `CLAUDE.md` | Arbeitshinweise für Claude Code in diesem Repo |
| `tasks/` | erster Satz: eine Testdatei pro Aufgabe und gemeinsame Test-Hilfen; Satz hard: ein Ordner pro Aufgabe |
| `results/*.jsonl` | eine Zeile pro Lauf mit allen Kennzahlen und dem Abschlussbericht des Modells |
| `runs/<label>/<aufgabe>-<n>/` | Arbeitsordner jedes Laufs mit repariertem Code und `transcript.json` (vollständiger Verlauf); nicht im Repo |
| `examples/` | vier vollständige Transkripte aus `runs/`, persönliche Pfade ersetzt |
| `costs.py` | Verbrauch und Kosten je Lauf aus den Transkripten |
| `docs/STUDIE.md` | diese Datei |
