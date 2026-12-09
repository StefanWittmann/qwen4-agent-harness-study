"""Auswertung von Logzeilen nach SPEC.md."""
import argparse
import math
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel

LINE = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z (DEBUG|INFO|WARN|ERROR) ([a-z0-9-]+): (.+)")
DURATION = re.compile(r"(.+) dur=(\d+)ms")


class Entry(BaseModel):
    timestamp: datetime
    level: str
    service: str
    message: str
    duration_ms: int | None = None


class Summary(BaseModel):
    total: int = 0
    malformed: int = 0
    by_level: dict[str, int] = {}
    error_rate: dict[str, float] = {}
    p95_ms: dict[str, int] = {}
    first: datetime | None = None
    last: datetime | None = None


def parse_line(line: str) -> Entry | None:
    match = LINE.fullmatch(line.strip())
    if not match:
        return None
    stamp, level, service, message = match.groups()
    try:
        timestamp = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    duration = None
    if tail := DURATION.fullmatch(message):
        message, duration = tail.group(1), int(tail.group(2))
    return Entry(timestamp=timestamp, level=level, service=service, message=message, duration_ms=duration)


def summarize(lines: Iterable[str], service: str | None = None) -> Summary:
    entries, malformed = [], 0
    for line in lines:
        if not line.strip():
            continue
        entry = parse_line(line)
        if entry is None:
            malformed += 1
        elif service is None or entry.service == service:
            entries.append(entry)
    counts, errors, durations = Counter(), Counter(), defaultdict(list)
    for e in entries:
        counts[e.service] += 1
        errors[e.service] += e.level == "ERROR"
        if e.duration_ms is not None:
            durations[e.service].append(e.duration_ms)
    stamps = [e.timestamp for e in entries]
    return Summary(
        total=len(entries), malformed=malformed, by_level=dict(Counter(e.level for e in entries)),
        error_rate={s: round(errors[s] / n, 3) for s, n in counts.items()},
        p95_ms={s: sorted(v)[math.ceil(0.95 * len(v)) - 1] for s, v in durations.items()},
        first=min(stamps, default=None), last=max(stamps, default=None))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("datei")
    parser.add_argument("--service")
    args = parser.parse_args(argv)
    path = Path(args.datei)
    if not path.is_file():
        print(f"Datei nicht gefunden: {path}", file=sys.stderr)
        return 2
    print(summarize(path.read_text(encoding="utf-8").splitlines(), args.service).model_dump_json())
    return 0


if __name__ == "__main__":
    sys.exit(main())
