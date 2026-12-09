"""logstats – wertet Logzeilen aus und gibt eine Zusammenfassung als JSON aus.

Zeilenformat:

    2026-12-08T10:15:30Z ERROR billing: Zahlung abgelehnt dur=412ms

Erlaubt sind die Standardbibliothek und pydantic.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from typing import Iterable

from pydantic import BaseModel

LEVELS = ("DEBUG", "INFO", "WARN", "ERROR")

# Zeitstempel (JJJJ-MM-TTThh:mm:ssZ), Level, Dienst, Nachricht; optional dur=<int>ms
LINE_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)"
    r" (?P<level>DEBUG|INFO|WARN|ERROR)"
    r" (?P<service>[a-z0-9-]+):"
    r" (?P<rest>.+)$"
)
DURATION_RE = re.compile(r"^(?P<message>.+) dur=(?P<ms>\d+)ms$")


class Entry(BaseModel):
    """Eine gültige Logzeile."""

    timestamp: datetime
    level: str
    service: str
    message: str
    duration_ms: int | None = None


class Summary(BaseModel):
    """Zusammenfassung über mehrere Logzeilen."""

    total: int
    malformed: int
    by_level: dict[str, int]
    error_rate: dict[str, float]
    p95_ms: dict[str, int]
    first: datetime | None
    last: datetime | None


def parse_line(line: str) -> Entry | None:
    """Parst eine Logzeile und gibt ein Entry zurück, sonst None."""
    match = LINE_RE.match(line.strip())
    if match is None:
        return None

    try:
        timestamp = datetime.fromisoformat(match.group("ts").replace("Z", "+00:00"))
    except ValueError:
        # z. B. Monat 13, Tag 32 oder 25:00:00
        return None

    rest = match.group("rest")
    duration_ms: int | None = None
    duration_match = DURATION_RE.match(rest)
    if duration_match is not None:
        message = duration_match.group("message")
        duration_ms = int(duration_match.group("ms"))
    else:
        message = rest

    return Entry(
        timestamp=timestamp,
        level=match.group("level"),
        service=match.group("service"),
        message=message,
        duration_ms=duration_ms,
    )


def _p95_nearest_rank(values: list[int]) -> int:
    """95. Perzentil nach Nearest-Rank: aufsteigend sortiert, Rang = ceil(0.95 * n)."""
    ordered = sorted(values)
    rank = math.ceil(0.95 * len(ordered))
    return ordered[rank - 1]


def summarize(lines: Iterable[str]) -> Summary:
    """Fasst gültige und ungültige Zeilen zusammen."""
    total = 0
    malformed = 0
    by_level: dict[str, int] = {}
    service_total: dict[str, int] = {}
    service_errors: dict[str, int] = {}
    service_durations: dict[str, list[int]] = {}
    first: datetime | None = None
    last: datetime | None = None

    for line in lines:
        if not line.strip():
            # Leere Zeilen zählen weder als gültig noch als ungültig.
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="logstats.py")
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
        # Nur gültige Zeilen dieses Dienstes auswerten; malformed zählt weiterhin
        # alle ungültigen Zeilen der Datei.
        kept: list[str] = []
        for line in lines:
            if not line.strip():
                continue
            entry = parse_line(line)
            if entry is None:
                kept.append(line)
            elif entry.service == args.service:
                kept.append(line)
        lines = kept

    summary = summarize(lines)
    print(json.dumps(summary.model_dump(mode="json")))
    return 0


if __name__ == "__main__":
    sys.exit(main())