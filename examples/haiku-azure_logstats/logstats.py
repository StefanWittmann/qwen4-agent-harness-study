"""Wertet Logzeilen aus: Zeilen parsen und eine Zusammenfassung erstellen."""

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import datetime, timezone

from pydantic import BaseModel

LINE_RE = re.compile(
    r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})Z"
    r" (DEBUG|INFO|WARN|ERROR)"
    r" ([a-z0-9-]+): (.+)"
)
DUR_RE = re.compile(r" dur=([0-9]+)ms$")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%S"


class Entry(BaseModel):
    timestamp: datetime
    level: str
    service: str
    message: str
    duration_ms: int | None


class Summary(BaseModel):
    total: int
    malformed: int
    by_level: dict[str, int]
    error_rate: dict[str, float]
    p95_ms: dict[str, int]
    first: datetime | None
    last: datetime | None


def parse_line(line: str) -> Entry | None:
    """Gibt für eine gültige Logzeile ein Entry zurück, sonst None."""
    match = LINE_RE.fullmatch(line.strip())
    if match is None:
        return None

    try:
        timestamp = datetime.strptime(match.group(1), TIME_FORMAT)
    except ValueError:
        return None
    timestamp = timestamp.replace(tzinfo=timezone.utc)

    rest = match.group(4)
    message = rest
    duration_ms = None
    dur_match = DUR_RE.search(rest)
    if dur_match is not None:
        head = rest[: dur_match.start()].rstrip()
        if head:
            message = head
            duration_ms = int(dur_match.group(1))

    return Entry(
        timestamp=timestamp,
        level=match.group(2),
        service=match.group(3),
        message=message,
        duration_ms=duration_ms,
    )


def _build_summary(entries: list[Entry], malformed: int) -> Summary:
    by_level = dict(Counter(entry.level for entry in entries))

    lines_per_service: Counter[str] = Counter()
    errors_per_service: Counter[str] = Counter()
    durations: dict[str, list[int]] = defaultdict(list)
    for entry in entries:
        lines_per_service[entry.service] += 1
        if entry.level == "ERROR":
            errors_per_service[entry.service] += 1
        if entry.duration_ms is not None:
            durations[entry.service].append(entry.duration_ms)

    error_rate = {
        service: round(errors_per_service[service] / count, 3)
        for service, count in lines_per_service.items()
    }

    p95_ms = {}
    for service, values in durations.items():
        values.sort()
        rank = math.ceil(0.95 * len(values))
        p95_ms[service] = values[rank - 1]

    timestamps = [entry.timestamp for entry in entries]
    return Summary(
        total=len(entries),
        malformed=malformed,
        by_level=by_level,
        error_rate=error_rate,
        p95_ms=p95_ms,
        first=min(timestamps) if timestamps else None,
        last=max(timestamps) if timestamps else None,
    )


def summarize(lines: Iterable[str]) -> Summary:
    """Wertet Logzeilen aus. Leere Zeilen zählen weder als gültig noch als ungültig."""
    entries: list[Entry] = []
    malformed = 0
    for line in lines:
        if not line.strip():
            continue
        entry = parse_line(line)
        if entry is None:
            malformed += 1
        else:
            entries.append(entry)
    return _build_summary(entries, malformed)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wertet eine Logdatei aus.")
    parser.add_argument("datei", help="Pfad zur Logdatei")
    parser.add_argument("--service", metavar="NAME", help="nur Zeilen dieses Dienstes auswerten")
    args = parser.parse_args(argv)

    try:
        with open(args.datei, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError as exc:
        print(f"Fehler: Datei '{args.datei}' kann nicht gelesen werden: {exc.strerror}", file=sys.stderr)
        return 2

    entries: list[Entry] = []
    malformed = 0
    for line in lines:
        if not line.strip():
            continue
        entry = parse_line(line)
        if entry is None:
            malformed += 1
        elif args.service is None or entry.service == args.service:
            entries.append(entry)

    summary = _build_summary(entries, malformed)
    print(json.dumps(summary.model_dump(mode="json"), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
