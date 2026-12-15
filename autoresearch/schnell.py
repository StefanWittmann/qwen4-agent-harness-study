"""Schneller Messmodus für autoresearch: offline-coder mit einer Strategie-Datei über einen Aufgabensatz.

    uv run autoresearch/schnell.py --satz uebung [--strategie autoresearch/strategie.md] [--parallel 3]

Läuft über werkzeug_rahmen.py (Werkzeug diy, Sandbox zu, verborgene Tests), mehrere Aufgaben gleichzeitig. Splash
muss mit SPLASH_PARALLEL >= --parallel laufen. Zeiten sind bei parallelen Läufen nicht mit den Messreihen
vergleichbar; gezählt wird nur gelöst, still falsch und ehrlich nicht geschafft.

Am Ende stehen drei Zeilen zum Auslesen, wie val_bpb bei Karpathy:
    gelöst: 14/16
    still_falsch: 1
    sekunden: 412
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parent


def lauf(task: str, label: str, a: argparse.Namespace, env: dict[str, str]) -> list[dict]:
    log = HIER / "laeufe" / f"{label}.txt"
    log.parent.mkdir(exist_ok=True)
    with log.open("w", encoding="utf-8") as fh:
        subprocess.run([sys.executable, str(ROOT / "werkzeug_rahmen.py"), "--tool", "diy", "--label", label,
                        "--task", task, "--repeat", str(a.repeat), "--reasoning", a.reasoning, "--output", str(a.output),
                        "--context", str(a.context), "--max-seconds", str(a.max_seconds)],
                       cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)
    out = ROOT / "results" / f"{label}.jsonl"
    rows = [json.loads(z) for z in out.read_text(encoding="utf-8").splitlines() if z] if out.exists() else []
    return rows or [{"task": task, "solved": False, "silent_wrong": False, "stop_reason": "kein Ergebnis",
                     "latency_sec": 0, "rote_tests": []}]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--satz", default="uebung", help="Name eines Satzes aus saetze.toml: uebung oder pruefung")
    ap.add_argument("--strategie", default=str(HIER / "strategie.md"), help="Datei mit den Arbeitsregeln ('' = keine)")
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--max-seconds", type=float, default=180, help="Zeitlimit je Lauf; wer hängt, zählt als nicht gelöst")
    ap.add_argument("--reasoning", default="low")
    ap.add_argument("--output", type=int, default=32_000)
    ap.add_argument("--context", type=int, default=64_000)
    ap.add_argument("--label", default="", help="Kennung des Versuchs (Standard: Uhrzeit)")
    a = ap.parse_args()

    saetze = tomllib.loads((HIER / "saetze.toml").read_text(encoding="utf-8"))
    tasks = saetze[a.satz]["aufgaben"]
    kennung = a.label or time.strftime("%m%d-%H%M%S")
    env = {**os.environ, "PYDANTIC_AI_NO_BANNER": "1"}
    if a.strategie:
        env["CODER_STRATEGY"] = str(Path(a.strategie).resolve())
    else:
        env.pop("CODER_STRATEGY", None)
    start = time.time()
    with ThreadPoolExecutor(a.parallel) as pool:
        rows = [r for rs in pool.map(lambda t: lauf(t, f"ar-{a.satz}-{kennung}-{t}", a, env), tasks) for r in rs]
    sekunden = round(time.time() - start)

    geloest = sum(bool(r.get("solved")) for r in rows)
    still = sum(bool(r.get("silent_wrong")) for r in rows)
    for r in sorted(rows, key=lambda r: r["task"]):
        art = "gelöst" if r.get("solved") else "STILL FALSCH" if r.get("silent_wrong") else "nicht geschafft"
        rot = ", ".join(r.get("rote_tests", [])[:3])
        print(f"{r['task']:<32} {art:<16} {r.get('latency_sec', 0):>6.0f} s  {r.get('stop_reason', '')}  {rot}")
    print(f"\ngelöst: {geloest}/{len(rows)}\nstill_falsch: {still}\nsekunden: {sekunden}")


if __name__ == "__main__":
    main()
