"""Coder-Agent für eine freie Aufgabe: Aufgabentext rein, Arbeit in einer Kopie in der Sandbox, am Ende die Änderungen.

    uv run agent.py "Baue ..." --name seite [--dir projektordner] [--three] [--sources QUELLEN.md] [--apply]

Der Agent ist `Coder()` aus pydantic-ai-harness mit dem Websuche-Tool (Tavily) und browser_check. Er arbeitet in
runs/agent/<name>/ unter sandbox-exec; der Projektordner bleibt unberührt, bis --apply die Änderungen zurückschreibt.
Abgenommen wird ohne vorbereitete Tests (harness.Sandbox.free_check): eigene Tests des Modells und jede HTML-Seite im
Browser. Das fängt technische Fehler, nicht inhaltliche: Aussagen auf der Seite prüft niemand.
"""
from __future__ import annotations

import argparse
import filecmp
import shutil
from pathlib import Path

from harness import ENDPOINTS, ROOT, Grounding, Limits, Task
from pai_harness import run_task

SEARCH_TOOL = ROOT / "tasks" / "web_search_tool" / "solution" / "tools" / "web_search.py"
THREE = ROOT / "tasks" / "shader_fix" / "repo" / "vendor"
SKIP = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", ".pydantic-ai-harness"}
OWN = {"pytest.ini", "transcript.json"}  # vom Harness angelegt, gehört nicht zum Ergebnis


def tree(folder: Path) -> dict[str, Path]:
    return {p.relative_to(folder).as_posix(): p for p in sorted(folder.rglob("*"))
            if p.is_file() and not SKIP & set(p.relative_to(folder).parts)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("task", help="Aufgabentext, oder @datei mit dem Aufgabentext")
    ap.add_argument("--name", required=True, help="Name des Laufs: Arbeitsordner runs/agent/<name>/")
    ap.add_argument("--dir", type=Path, help="Projektordner als Startzustand (ohne: leerer Ordner)")
    ap.add_argument("--three", action="store_true", help="three.js 0.187.0 nach vendor/ legen")
    ap.add_argument("--sources", help="Datei, die mindestens eine URL aus den Suchtreffern nennen muss, z. B. QUELLEN.md")
    ap.add_argument("--apply", action="store_true", help="Änderungen nach dem Lauf in --dir zurückschreiben")
    ap.add_argument("--endpoint", choices=ENDPOINTS, default="splash")
    ap.add_argument("--max-steps", type=int, default=60)
    ap.add_argument("--max-tokens", type=int, default=1_500_000)
    ap.add_argument("--max-seconds", type=float, default=1800)
    a = ap.parse_args()

    prompt = Path(a.task[1:]).read_text(encoding="utf-8") if a.task.startswith("@") else a.task
    start = tree(a.dir.resolve()) if a.dir else {}
    files = {**start, "tools/web_search.py": SEARCH_TOOL}
    if a.three:
        files.update({f"vendor/{p.name}": p for p in sorted(THREE.iterdir())})
    task = Task(name=a.name, prompt=prompt, files=files, free=True, tools=True, browser_tool=True, env=["TAVILY_API_KEY"],
                commands=["pytest", "ls", "grep", "python"],
                grounding=Grounding(tool="web_search", file=a.sources) if a.sources else None)
    limits = Limits(max_steps=a.max_steps, max_total_tokens=a.max_tokens, max_seconds=a.max_seconds)
    workdir = ROOT / "runs" / "agent" / a.name
    m = run_task(task, a.endpoint, workdir, limits, variant="coder")

    result = {rel: p for rel, p in tree(workdir).items() if rel not in OWN}
    new = sorted(rel for rel in result if rel not in files)
    changed = sorted(rel for rel in result if rel in start and not filecmp.cmp(result[rel], start[rel], shallow=False))
    print(f"\n{'ANGENOMMEN' if m.solved else 'NICHT ANGENOMMEN'} ({m.stop_reason}): {m.steps} Schritte, {m.tool_calls} "
          f"Tool-Aufrufe, {m.prompt_tokens + m.completion_tokens} Tokens, {m.latency_sec:.0f}s, rote Checks: {m.failed_checks}")
    if m.report:
        print(f"Bericht des Agenten: {m.report.summary}")
    print(f"Arbeitsordner: {workdir}")
    for label, rels in (("neu", new), ("geändert", changed)):
        for rel in rels:
            print(f"  {label}: {rel}")
    if a.apply and a.dir and m.solved:
        for rel in new + changed:
            target = a.dir.resolve() / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(result[rel], target)
        print(f"Zurückgeschrieben nach {a.dir}: {len(new + changed)} Datei(en)")
    elif a.apply:
        print("Nichts zurückgeschrieben: --apply braucht --dir und ein angenommenes Ergebnis.")


if __name__ == "__main__":
    main()
