"""Der eigene Harness „coder“ im selben Rahmen wie die fertigen Werkzeuge (werkzeug_rahmen.py).

Gleiche Aufgaben, gleicher Blindmodus, gleiche Auswertung und gleiche Ergebniszeilen: Teilpunkte, Zwischenstände,
Bilder, Token am Server gezählt. Wie bei den Werkzeugen begrenzt nur die Zeit einen Lauf; die Schritt- und
Token-Grenzen der Aufgaben sind hier aufgehoben, weil opencode, Claude Code und Hermes sie auch nicht kennen.
Aus demselben Grund schickt der coder hier keine Temperatur mit.

    SPLASH_REASONING=low uv run coder_rahmen.py --label NAME [--task ...] [--repeat 3] [--output 32000] --server-log LOG
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import threading
import time
from importlib.metadata import version as dist_version
from pathlib import Path
from typing import Any

import harness
from harness import ROOT, Limits, load_tasks, prepare, score_blind
from pai_harness import run_task as coder_run
from werkzeug_rahmen import MAX_OUT, NO_FOREIGN_BROWSER, NO_NETWORK, STANDARD, count, pictures, score_copy, server_requests

# Gleiche Bedingungen wie bei opencode, Claude Code und Hermes: keine Temperatur in der Anfrage, der Server nimmt
# die Vorgabe des Modells. Für sich genommen (harness.py run) schickt der coder weiter 0,2.
os.environ["CODER_OHNE_TEMPERATUR"] = "1"

# Dieselbe geschlossene Sandbox wie bei den fertigen Werkzeugen: Netz nur zum eigenen Rechner, keine heruntergeladenen
# Browser. Gilt für die Befehle des coders und für die Prüfungen danach (die nur localhost brauchen).
_profile = harness.sandbox_profile
harness.sandbox_profile = lambda root, browser=False: "\n".join([_profile(root, browser), *NO_NETWORK, *NO_FOREIGN_BROWSER])

GIT = ["git", "-c", "user.name=Rahmen", "-c", "user.email=rahmen@example.invalid", "-c", "commit.gpgsign=false"]


def start_commit(task: Any, workdir: Path, limits: Limits) -> str:
    """Hält den Startzustand nachträglich als Commit im Laufordner fest, damit sich die Änderungen als Diff zeigen lassen."""
    start = workdir.parent / "_start" / workdir.name
    shutil.rmtree(start, ignore_errors=True)
    root = prepare(task, start, limits, need_secrets=False).root
    subprocess.run(["git", "init", "-q"], cwd=workdir, check=True)
    at = ["--git-dir", str(workdir / ".git"), "--work-tree", str(root)]
    subprocess.run([*GIT, *at, "add", "-A"], cwd=root, check=True)
    subprocess.run([*GIT, *at, "commit", "-q", "-m", "Startzustand"], cwd=root, check=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=workdir, capture_output=True, text=True).stdout.strip()
    shutil.rmtree(start, ignore_errors=True)
    return sha


def run_one(task: Any, workdir: Path, limits: Limits, a: argparse.Namespace, version: str) -> dict[str, Any]:
    home = (workdir.parent / "_werkzeug" / workdir.name).resolve()
    shots = workdir.parent / "_staende" / workdir.name
    for d in (home, shots):
        shutil.rmtree(d, ignore_errors=True)
    home.mkdir(parents=True)
    marks = sorted(s for s in a.marken if s < limits.max_seconds)

    def snapshot(sec: int) -> None:  # Zwischenstand: Kopie des Laufordners, bewertet wird sie erst nach dem Lauf
        try:
            shutil.copytree(workdir, shots / f"t{sec}", symlinks=True, ignore_dangling_symlinks=True,
                            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "node_modules"))
        except OSError:
            pass

    timers = [threading.Timer(s, snapshot, [s]) for s in marks]
    offset = a.server_log.stat().st_size if a.server_log else 0
    start = time.time()
    for t in timers:
        t.start()
    try:
        m = coder_run(task, "splash", workdir, limits, variant=a.variant)
    finally:
        for t in timers:
            t.cancel()
    seconds = round(time.time() - start, 2)
    time.sleep(3)  # der Server schreibt seine letzte Zeile nach dem Ende der Antwort
    workdir = workdir.resolve()
    req = server_requests(a.server_log, offset)
    reported = {"steps": m.steps, "input": m.prompt_tokens, "output": m.completion_tokens}
    m.latency_sec = seconds
    if req:
        m.prompt_tokens, m.completion_tokens = int(sum(r["input"] for r in req)), int(sum(r["output"] for r in req))
    score_blind(m, task, workdir, limits)
    if m.stop_reason == "solved" and not m.solved:  # abgegeben, aber versteckte Tests rot: wie bei den Werkzeugen
        m.stop_reason = "delivered"
    verdict = (workdir / "bewertung.txt").read_text(encoding="utf-8", errors="replace")
    final = count(verdict)
    staende = {str(s): (score_copy(task, shots / f"t{s}", limits)["passed"] if (shots / f"t{s}").is_dir() else final["passed"])
               for s in sorted(x for x in a.marken if x < limits.max_seconds)}
    try:
        bilder = pictures(task, workdir, home, start_commit(task, workdir, limits))
    except Exception as exc:  # Bilder sind Beiwerk: Ein Fehler dort darf die Messreihe nicht abbrechen.
        bilder = {"fehler": repr(exc)}
    return {**m.model_dump(), "tool": a.variant, "tool_version": version, "reasoning": a.reasoning, "output_limit": a.output,
            "context_limit": None, "browser": task.browser_tool, "tests": final, "staende": staende,
            "rote_tests": sorted(set(re.findall(r"(?:FAILED|ERROR) \S+::(\S+)", verdict))), "bilder": bilder,
            "tool_reported": reported, "usage_file": None, "last_text": (m.report.summary[-600:] if m.report else ""),
            "server": {"requests": len(req), "input": sum(r["input"] for r in req), "cached": sum(r["cached"] for r in req),
                       "output": sum(r["output"] for r in req), "max_input": max((r["input"] for r in req), default=0),
                       "first_input": req[0]["input"] if req else 0, "ttft_sec": round(sum(r["ttft_sec"] for r in req), 2),
                       "inputs": [r["input"] for r in req]} if a.server_log else None}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", required=True, help="Name der Ergebnisdatei und des Ordners unter runs/")
    ap.add_argument("--task", action="append", help=f"Aufgabe (mehrfach möglich); Standard: {', '.join(STANDARD)}")
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--output", type=int, default=MAX_OUT, help="Ausgabegrenze je Antwort")
    ap.add_argument("--max-seconds", type=float, help="Zeitlimit je Lauf; Standard ist der Wert der Aufgabe")
    ap.add_argument("--server-log", type=Path, help="Log des Splash-Servers: Token je Lauf werden dort gezählt")
    ap.add_argument("--marken", type=lambda s: [int(x) for x in s.split(",") if x], default=[600, 1200, 2400])
    ap.add_argument("--browser", action="store_true", help="Browser-Aufgaben: Werkzeug browser_check")
    ap.add_argument("--rein", action="store_true", help="Coder ab Werk: ohne Zusatz zur Anleitung und ohne Abgabe-Prüfung")
    ap.add_argument("--version", action="store_true", help="nur die Version ausgeben")
    a = ap.parse_args()
    a.reasoning = os.environ.get("SPLASH_REASONING", "none")
    a.variant = "coder-rein" if a.rein else "coder"
    version = f"pydantic-ai-harness {dist_version('pydantic-ai-harness')}, pydantic-ai {dist_version('pydantic-ai-slim')}"
    if a.version:
        print(f"coder ({version})")
        return
    names = a.task or STANDARD
    tasks = [t for n in names for t in load_tasks() if t.name == n]
    if len(tasks) != len(names):
        raise SystemExit("Aufgabe nicht gefunden.")
    out = ROOT / "results" / f"{a.label}.jsonl"
    if out.exists():
        raise SystemExit(f"{out} gibt es schon: anderes --label wählen.")
    rows = []
    with out.open("w", encoding="utf-8") as fh:
        for task in tasks:
            limits = Limits(**{**task.limits, **({"max_seconds": a.max_seconds} if a.max_seconds else {}),
                               "max_steps": 100_000, "max_total_tokens": 10**12, "max_output_tokens": a.output})
            for i in range(1, a.repeat + 1):
                row = run_one(task.model_copy(update={"blind": True, "browser_tool": a.browser and task.browser}), ROOT / "runs" / a.label / f"{task.name}-{i}", limits, a, version)
                rows.append(row)
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                s = row["server"] or {}
                print(f"[{a.label}] {task.name} #{i}: {row['stop_reason']}, verborgene Tests "
                      f"{'grün' if row['hidden_green'] else 'ROT'} ({row['tests']['passed']} bestanden, {row['tests']['failed'] + row['tests']['errors']} nicht), "
                      f"{row['steps']} Schritte, {row['tool_calls']} Werkzeug-Aufrufe, {row['latency_sec']} s, "
                      f"Server: {s.get('requests', '-')} Anfragen, Eingabe {s.get('input', '-')}, größte {s.get('max_input', '-')}, "
                      f"Ausgabe {s.get('output', '-')}", flush=True)
    n = len(rows)
    print(f"\n{sum(r['solved'] for r in rows)} von {n} gelöst, {sum(r['silent_wrong'] for r in rows)} still falsch, "
          f"Ø {sum(r['latency_sec'] for r in rows) / n:.1f} s über alle Läufe\nEinzelwerte: {out}")


if __name__ == "__main__":
    main()
