"""logstats – Auswertung von Logzeilen.

Siehe SPEC.md. Erlaubt sind die Standardbibliothek und pydantic.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from typing import Iterable, Optional

from pydantic import BaseModel, ConfigDict, field_validator

LEVELS = ("DEBUG", "INFO", "WARN", "ERROR")

# Zeitstempel: JJJJ-MM-TTThh:mm:ssZ
_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
# Dienst: Kleinbuchstaben, Ziffern und '-'
_SERVICE_RE = re.compile(r"[a-z0-9-]+")
# optionale Dauer am Zeilenende: ' dur=<ganze Zahl>ms'
_DURATION_RE = re.compile(r" dur=(-?\d+)ms$")


class Entry(BaseModel):
    """Eine gültige Logzeile."""

    model_config = ConfigDict(frozen=True)

    timestamp: datetime
    level: str
    service: str
    message: str
    duration_ms: Optional[int] = None

    @field_validator("level")
    @classmethod
    def _check_level(cls, v: str) -> str:
        if v not in LEVELS:
            raise ValueError(f"level muss eines von {LEVELS} sein")
        return v

    @field_validator("service")
    @classmethod
    def _check_service(cls, v: str) -> str:
        if not _SERVICE_RE.fullmatch(v):
            raise ValueError("service enthält ungültige Zeichen")
        return v

    @field_validator("message")
    @classmethod
    def _check_message(cls, v: str) -> str:
        if not v:
            raise ValueError("message darf nicht leer sein")
        return v


class Summary(BaseModel):
    """Aggregierte Statistik über Logzeilen."""

    total: int
    malformed: int
    by_level: dict[str, int]
    error_rate: dict[str, float]
    p95_ms: dict[str, int]
    first: Optional[datetime] = None
    last: Optional[datetime] = None


def parse_line(line: str) -> Optional[Entry]:
    """Parst eine Logzeile und gibt ein Entry zurück, sonst None."""
    text = line.strip()
    if not text:
        return None

    parts = text.split(" ", 2)
    if len(parts) < 3:
        return None

    ts_text, level, rest = parts

    if not _TS_RE.fullmatch(ts_text):
        return None
    try:
        timestamp = datetime.strptime(ts_text, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
    except ValueError:
        return None

    if level not in LEVELS:
        return None

    if not _SERVICE_RE.match(rest):
        return None
    if ":" not in rest:
        return None
    service, message = rest.split(":", 1)
    if not _SERVICE_RE.fullmatch(service):
        return None
    if not message.startswith(" "):
        return None
    message = message[1:]

    duration_ms: Optional[int] = None
    match = _DURATION_RE.search(message)
    if match:
        candidate = message[: match.start()]
        if candidate:
            duration_ms = int(match.group(1))
            message = candidate
        else:
            # Die Zeile endet auf ' dur=<Zahl>ms', lässt aber keine Nachricht:
            # dann ist 'dur=...' Teil der Nachricht, keine Dauer.
            return None

    if not message:
        return None

    return Entry(
        timestamp=timestamp,
        level=level,
        service=service,
        message=message,
        duration_ms=duration_ms,
    )


def _p95_nearest_rank(values: list[int]) -> int:
    """95. Perzentil nach Nearest-Rank: Rang = ceil(0.95 * n), 1-basiert."""
    ordered = sorted(values)
    rank = math.ceil(0.95 * len(ordered))
    return ordered[rank - 1]


def summarize(lines: Iterable[str]) -> Summary:
    """ Fasst Logzeilen zusammen.

    Leere (oder nur aus Leerraum bestehende) Zeilen zählen weder als gültig
    noch als ungültig.
    """
    total = 0
    malformed = 0
    by_level: dict[str, int] = {}
    service_total: dict[str, int] = {}
    service_errors: dict[str, int] = {}
    service_durations: dict[str, list[int]] = {}
    first: Optional[datetime] = None
    last: Optional[datetime] = None

    for line in lines:
        if not line.strip():
            continue
        entry = parse_line(line)
        if entry is None:
            malformed += 1
            continue

        total += 1
        by_level[entry.level] = by_level.get(entry.level, 0) + 1
        service_total[entry.service] = service_total.get(entry.service, 0) + 1
        if entry.level == "ERROR":
            service_errors[entry.service] = service_errors.get(entry.service, 0) + 1
        if entry.duration_ms is not None:
            service_durations.setdefault(entry.service, []).append(entry.duration_ms)

        if first is None or entry.timestamp < first:
            first = entry.timestamp
        if last is None or entry.timestamp > last:
            last = entry.timestamp

    error_rate = {
        service: round(service_errors.get(service, 0) / count, 3)
        for service, count in service_total.items()
    }
    p95_ms = {
        service: _p95_nearest_rank(durations)
        for service, durations in service_durations.items()
    }

    return Summary(
        total=total,
        malformed=malformed,
        by_level=by_level,
        error_rate=error_rate,
        p95_ms=p95_ms,
        first=first,
        last=last,
    )


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="logstats.py", description="Logzeilen auswerten."
    )
    parser.add_argument("datei", help="Logdatei")
    parser.add_argument("--service", help="nur Zeilen dieses Dienstes auswerten")
    args = parser.parse_args(argv)

    try:
        with open(args.datei, encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as exc:
        print(f"logstats: {exc.strerror}: {args.datei}", file=sys.stderr)
        return 2

    if args.service is not None:
        lines = [
            line
            for line in lines
            if (entry := parse_line(line)) is not None
            and entry.service == args.service
        ]

    summary = summarize(lines)
    print(json.dumps(summary.model_dump(mode="json")))
    return 0


if __name__ == "__main__":
    sys.exit(main())