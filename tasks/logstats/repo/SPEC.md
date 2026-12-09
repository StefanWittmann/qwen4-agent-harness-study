# logstats

Eine Datei `logstats.py` im Arbeitsverzeichnis, die Logzeilen auswertet. Erlaubt sind die Standardbibliothek und pydantic.

## Zeilenformat

    2026-12-08T10:15:30Z ERROR billing: Zahlung abgelehnt dur=412ms

- Zeitstempel: UTC im Format `JJJJ-MM-TTThh:mm:ssZ`, ein gültiges Datum.
- Level: genau eines von `DEBUG`, `INFO`, `WARN`, `ERROR`, in Großbuchstaben.
- Dienst: Kleinbuchstaben, Ziffern und `-`, direkt gefolgt von `:` und einem Leerzeichen.
- Nachricht: der Rest der Zeile, mindestens ein Zeichen. Sie darf selbst `:` enthalten.
- Dauer (optional): endet die Zeile mit ` dur=<ganze Zahl>ms`, ist das die Dauer in Millisekunden und gehört
  nicht zur Nachricht.

Die drei ersten Teile sind durch genau ein Leerzeichen getrennt. Leerraum am Zeilenanfang und -ende wird ignoriert.

## `parse_line(line: str) -> Entry | None`

Gibt für eine gültige Zeile ein `Entry` zurück, sonst `None`. `Entry` ist ein pydantic-Modell mit den Feldern

- `timestamp: datetime` (mit Zeitzone UTC)
- `level: str`
- `service: str`
- `message: str`
- `duration_ms: int | None`

## `summarize(lines: Iterable[str]) -> Summary`

`Summary` ist ein pydantic-Modell mit den Feldern

- `total: int`: Zahl der gültigen Zeilen
- `malformed: int`: Zahl der ungültigen Zeilen. Zeilen, die leer sind oder nur aus Leerraum bestehen, zählen
  weder als gültig noch als ungültig.
- `by_level: dict[str, int]`: Zahl der gültigen Zeilen je Level; Level ohne Zeile fehlen.
- `error_rate: dict[str, float]`: je Dienst der Anteil der `ERROR`-Zeilen an seinen Zeilen, auf drei
  Nachkommastellen gerundet.
- `p95_ms: dict[str, int]`: je Dienst das 95. Perzentil seiner Dauern nach der Nearest-Rank-Methode: Dauern
  aufsteigend sortieren, Rang = aufgerundet(0,95 · Anzahl), der Wert an diesem Rang (bei 1 beginnend).
  Dienste ohne eine einzige Dauer fehlen.
- `first: datetime | None` und `last: datetime | None`: frühester und spätester Zeitstempel der gültigen Zeilen,
  `None` ohne gültige Zeile. Die Zeilen müssen nicht zeitlich sortiert sein.

## Kommandozeile

    python logstats.py DATEI [--service NAME]

Gibt die `Summary` der Datei als JSON auf der Standardausgabe aus (ein JSON-Objekt mit genau den Feldern oben,
Zeitstempel als ISO-Text) und endet mit Exit-Code 0. Mit `--service NAME` werden nur die gültigen Zeilen dieses
Dienstes ausgewertet; `malformed` zählt weiterhin alle ungültigen Zeilen der Datei. Gibt es die Datei nicht,
steht eine Fehlermeldung auf der Standardfehlerausgabe, die Standardausgabe bleibt leer und der Exit-Code ist 2.
