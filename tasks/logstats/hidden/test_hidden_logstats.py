import json
import subprocess
import sys
from datetime import datetime, timezone

import pytest

from logstats import parse_line, summarize

UTC = timezone.utc


def test_parse_full_line():
    e = parse_line("2026-12-08T10:15:31Z ERROR billing: Zahlung abgelehnt: Karte gesperrt dur=412ms")
    assert e.timestamp == datetime(2026, 12, 8, 10, 15, 31, tzinfo=UTC)
    assert e.timestamp.utcoffset().total_seconds() == 0
    assert (e.level, e.service, e.message, e.duration_ms) == ("ERROR", "billing", "Zahlung abgelehnt: Karte gesperrt", 412)


def test_parse_without_duration_and_with_whitespace():
    e = parse_line("  2026-01-02T03:04:05Z DEBUG auth-2: dur=5ms steht mitten im Text \n")
    assert (e.service, e.message, e.duration_ms) == ("auth-2", "dur=5ms steht mitten im Text", None)


@pytest.mark.parametrize("line", [
    "das ist keine Logzeile",
    "2026-13-08T10:15:36Z INFO api: Monat 13",
    "2026-02-30T10:15:36Z INFO api: 30. Februar",
    "2026-12-08T10:15:37Z info api: Level klein",
    "2026-12-08T10:15:37Z FATAL api: unbekanntes Level",
    "2026-12-08T10:15:37Z INFO Api: Dienst mit Großbuchstaben",
    "2026-12-08T10:15:37Z INFO api Doppelpunkt fehlt",
    "2026-12-08T10:15:37Z  INFO api: zwei Leerzeichen",
    "2026-12-08 10:15:37 INFO api: falscher Zeitstempel",
    "2026-12-08T10:15:37Z INFO api: ",
    "",
])
def test_parse_rejects(line):
    assert parse_line(line) is None


LINES = [
    "2026-12-08T10:00:05Z INFO api: a dur=100ms",
    "2026-12-08T10:00:01Z ERROR api: b dur=300ms",
    "",
    "   ",
    "kaputt",
    "2026-12-08T10:00:09Z WARN api: c",
    "2026-12-08T09:59:59Z ERROR billing: d",
    "2026-12-08T10:00:02Z INFO api: e dur=200ms",
    "2026-12-08T10:00:03Z INFO worker-1: f dur=7ms",
    "auch kaputt",
]


def test_summarize_counts_and_range():
    s = summarize(LINES)
    assert (s.total, s.malformed) == (6, 2)
    assert s.by_level == {"INFO": 3, "ERROR": 2, "WARN": 1}
    assert s.first == datetime(2026, 12, 8, 9, 59, 59, tzinfo=UTC)
    assert s.last == datetime(2026, 12, 8, 10, 0, 9, tzinfo=UTC)


def test_summarize_rates_and_percentiles():
    s = summarize(LINES)
    assert s.error_rate == {"api": 0.25, "billing": 1.0, "worker-1": 0.0}
    assert s.p95_ms == {"api": 300, "worker-1": 7}


def test_error_rate_is_rounded():
    lines = [f"2026-12-08T10:00:0{i}Z {'ERROR' if i < 2 else 'INFO'} api: x" for i in range(3)]
    assert summarize(lines).error_rate == {"api": 0.667}


def test_p95_nearest_rank():
    def lines(n):
        return [f"2026-12-08T10:00:00Z INFO s: x dur={d}ms" for d in range(n, 0, -1)]
    assert summarize(lines(20)).p95_ms == {"s": 19}
    assert summarize(lines(21)).p95_ms == {"s": 20}
    assert summarize(lines(100)).p95_ms == {"s": 95}
    assert summarize(lines(1)).p95_ms == {"s": 1}


def test_summarize_empty_and_generator():
    s = summarize(line for line in ["", "kaputt"])
    assert (s.total, s.malformed, s.by_level, s.error_rate, s.p95_ms, s.first, s.last) == (0, 1, {}, {}, {}, None, None)


def run_cli(*args):
    return subprocess.run([sys.executable, "logstats.py", *args], capture_output=True, text=True, timeout=30)


def test_cli_json(tmp_path):
    path = tmp_path / "x.log"
    path.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    proc = run_cli(str(path))
    assert proc.returncode == 0
    data = json.loads(proc.stdout)
    assert set(data) == {"total", "malformed", "by_level", "error_rate", "p95_ms", "first", "last"}
    assert (data["total"], data["malformed"], data["p95_ms"]) == (6, 2, {"api": 300, "worker-1": 7})
    assert datetime.fromisoformat(data["first"].replace("Z", "+00:00")) == datetime(2026, 12, 8, 9, 59, 59, tzinfo=UTC)


def test_cli_service_filter(tmp_path):
    path = tmp_path / "x.log"
    path.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    data = json.loads(run_cli(str(path), "--service", "billing").stdout)
    assert (data["total"], data["malformed"], data["by_level"], data["error_rate"], data["p95_ms"]) == (
        1, 2, {"ERROR": 1}, {"billing": 1.0}, {})


def test_cli_missing_file(tmp_path):
    proc = run_cli(str(tmp_path / "fehlt.log"))
    assert proc.returncode == 2
    assert proc.stdout == "" and proc.stderr.strip()
