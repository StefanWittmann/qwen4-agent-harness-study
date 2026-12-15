"""Rahmen für fertige Agenten-Werkzeuge: dieselben Aufgaben wie harness.py, aber opencode, Claude Code oder
Hermes Agent arbeiten statt eines Harness.

Je Lauf: Startzustand der Aufgabe in runs/<label>/<aufgabe>-<n>/ legen, das Werkzeug ohne Rückfragen darin arbeiten
lassen (ganzer Prozess unter sandbox-exec, eigener Benutzerordner je Lauf unter runs/<label>/_werkzeug/), Zeit und
Abbruch überwachen, danach die verborgenen Tests ohne Rückmeldung ausführen (score_blind wie bei --blind).

Das Werkzeug bekommt nur den Aufgabentext, keinen Systemtext des Harness: Verglichen wird das Paket im
Auslieferungszustand. "Abgegeben" heißt: Das Werkzeug hat sich von selbst und ohne Fehler beendet.
Token und Anfragen werden am Splash-Server gezählt (--server-log), für alle Werkzeuge gleich. Denken stellt der
Server für alle Anfragen fest ein (SPLASH_REASONING_EFFORT beim Start); --reasoning hält es nur im Ergebnis fest
und reicht es bei opencode zusätzlich durch.

    uv run werkzeug_rahmen.py --tool opencode --label blind-opencode-qwen4-think-low --reasoning low --server-log <log>

Programme: OPENCODE_BIN, CLAUDE_BIN (Standard: im PATH), HERMES_PYTHON (Python der Hermes-Installation).
Der Lauf ruft ein Modell auf: vorher fragen.
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

from harness import (BROWSER_CHECK, CONFINED, PS_MODULES, ENDPOINTS, NO_BROWSER, PROBE, ROOT, SANDBOX_EXEC, Limits, RunMetrics, Sandbox, confine, load_tasks,
                     prepare, score_blind)

EP = ENDPOINTS["splash"]
STANDARD = ["config_report", "logstats", "shop_totals"]
MAX_OUT = Limits().max_output_tokens
ABGABE_VERSUCHE = 10  # wie retries=10 des coder-Agenten: die elfte Ablehnung beendet den Lauf
# Zeile des Splash-Servers je fertiger Anfrage: Eingabe, davon aus dem Cache, Ausgabe, Zeit bis zum ersten Token, Tempo
DONE = re.compile(r"Done · request (\d+) · input ([\d,]+) · cached ([\d,]+).*? · output ([\d,]+) .*?TTFT ([\d.]+)s · ([\d.]+) tok/s")


def which(env: str, default: str) -> str:
    return shutil.which(os.environ.get(env, default)) or ""


def quiet_version(argv: list[str]) -> str:
    with tempfile.TemporaryDirectory() as tmp:  # eigener Benutzerordner, damit das Werkzeug im echten nichts anlegt
        env = {"PATH": os.environ.get("PATH", ""), "HOME": tmp, "XDG_CONFIG_HOME": f"{tmp}/c", "XDG_DATA_HOME": f"{tmp}/d",
               "XDG_CACHE_HOME": f"{tmp}/ca", "XDG_STATE_HOME": f"{tmp}/s", "HERMES_HOME": f"{tmp}/h", "CLAUDE_CONFIG_DIR": f"{tmp}/cl"}
        out = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=env, timeout=60).stdout
    return (out.strip().splitlines() or ["?"])[0]


class Opencode:
    name = "opencode"

    def __init__(self) -> None:
        self.bin = which("OPENCODE_BIN", "opencode")
        self.read = [Path(self.bin).resolve().parents[2]] if self.bin else []

    def version(self) -> str:
        return quiet_version([self.bin, "--version"])

    @staticmethod
    def env(home: Path) -> dict[str, str]:
        return {"XDG_CONFIG_HOME": str(home / "config"), "XDG_DATA_HOME": str(home / "data"),
                "XDG_CACHE_HOME": str(home / "cache"), "XDG_STATE_HOME": str(home / "state"), "OPENCODE_DISABLE_CLAUDE_CODE": "1"}

    def template(self) -> Path:
        """Einmal eingerichteter Benutzerordner. opencode installiert beim ersten Start in einem leeren Ordner ein
        Zusatzpaket (@opencode-ai/plugin) und lädt die Modellliste; das hielt den ersten längeren Werkzeug-Aufruf
        um rund 40 s auf (gemessen am 14.12.). Im Alltag geschieht das einmal, nicht je Aufgabe: Also einmal an
        einer Attrappe ohne Modell starten und Einstellungs- und Cache-Ordner für jeden Lauf kopieren."""
        t = ROOT / "runs" / f"_vorlage-opencode-{self.version()}"
        if (t / "fertig").exists():
            return t
        shutil.rmtree(t, ignore_errors=True)
        (t / "config" / "opencode").mkdir(parents=True)
        (t / "arbeit").mkdir()
        ready = t / "config" / "opencode" / "package-lock.json"

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # antwortet erst, wenn die Installation fertig ist
                self.rfile.read(int(self.headers.get("Content-Length", 0)))
                end = time.time() + 240
                while not ready.exists() and time.time() < end:
                    time.sleep(1)
                time.sleep(3)
                chunk = {"id": "x", "object": "chat.completion.chunk", "model": "x",
                         "choices": [{"index": 0, "delta": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}]}
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                self.wfile.write(f"data: {json.dumps(chunk)}\n\ndata: [DONE]\n\n".encode())

            def log_message(self, *args: Any) -> None:
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cfg = {"model": "x/x", "autoupdate": False, "share": "disabled", "provider": {"x": {
            "npm": "@ai-sdk/openai-compatible", "options": {"baseURL": f"http://127.0.0.1:{server.server_port}/v1"},
            "models": {"x": {"name": "x"}}}}}
        (t / "config" / "opencode" / "opencode.json").write_text(json.dumps(cfg), encoding="utf-8")
        try:
            subprocess.run([self.bin, "run", "ok"], cwd=t / "arbeit", stdin=subprocess.DEVNULL, capture_output=True, timeout=300,
                           env={"PATH": os.environ.get("PATH", ""), "HOME": str(t), "TERM": "dumb", **self.env(t)})
        finally:
            server.shutdown()
        if not ready.exists():
            raise SystemExit("opencode hat sich in der Vorlage nicht eingerichtet (package-lock.json fehlt).")
        for rest in ("data", "state", "arbeit"):
            shutil.rmtree(t / rest, ignore_errors=True)
        (t / "config" / "opencode" / "opencode.json").unlink()
        (t / "fertig").write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")
        return t

    def setup(self, home: Path, prompt: str, a: argparse.Namespace) -> tuple[list[str], dict[str, str]]:
        t = self.template()
        for part in ("config", "cache"):
            if (t / part).is_dir():
                subprocess.run(["cp", "-cR", str(t / part), str(home / part)], check=True)  # -c: Klon, belegt keinen Platz
        cfg = {
            "$schema": "https://opencode.ai/config.json", "model": "splash/qwen4", "autoupdate": False, "share": "disabled",
            "permission": "allow",
            "provider": {"splash": {
                "npm": "@ai-sdk/openai-compatible", "name": "Splash", "options": {"baseURL": f"{EP['url']}/v1"},
                "models": {"qwen4": {"id": EP["model"], "name": EP["model"], "reasoning": True, "tool_call": True,
                                     "limit": {"context": a.context, "output": a.output},
                                     # kommt beim Server als reasoning_effort an (an einer Attrappe geprüft)
                                     "options": {"reasoningEffort": a.reasoning}}}}},
        }
        (home / "config" / "opencode").mkdir(parents=True, exist_ok=True)
        (home / "config" / "opencode" / "opencode.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        return [self.bin, "run", "--format", "json", "--model", "splash/qwen4", prompt], self.env(home)

    @staticmethod
    def again(argv: list[str], message: str) -> list[str]:
        """Dieselbe Sitzung mit einer neuen Nachricht fortsetzen (Abgabe-Prüfung): der Aufgabentext steht zuletzt."""
        base = argv[:-1]
        return [*base, *([] if "--continue" in base else ["--continue"]), message]

    def parse(self, home: Path, out: str) -> dict[str, Any]:
        r: dict[str, Any] = {"steps": 0, "tool_calls": 0, "tool_errors": 0, "input": 0, "output": 0, "text": "", "error": ""}
        for ev in json_lines(out):
            kind, part = ev.get("type"), ev.get("part") or {}
            if kind == "step_finish":
                t = part.get("tokens") or {}
                r["steps"] += 1
                r["input"] += t.get("input", 0) + (t.get("cache") or {}).get("read", 0)
                r["output"] += t.get("output", 0) + t.get("reasoning", 0)
            elif kind == "tool_use":
                r["tool_calls"] += 1
                r["tool_errors"] += (part.get("state") or {}).get("status") == "error"
            elif kind == "text":
                r["text"] = part.get("text", "")
            elif kind == "error":
                r["error"] = json.dumps(ev.get("error"), ensure_ascii=False)[:300]
        return r


class ClaudeCode:
    name = "claude-code"

    def __init__(self) -> None:
        self.bin = which("CLAUDE_BIN", "claude")
        self.read = [Path(self.bin).resolve().parents[1]] if self.bin else []

    def version(self) -> str:
        return quiet_version([self.bin, "--version"]).split()[0]

    def setup(self, home: Path, prompt: str, a: argparse.Namespace) -> tuple[list[str], dict[str, str]]:
        # Splash spricht die Messages-Schnittstelle; ein beliebiger Schlüssel ersetzt die Anmeldung.
        return ([self.bin, "-p", prompt, "--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions",
                 "--model", EP["model"]],
                {"CLAUDE_CONFIG_DIR": str(home / "claude"), "ANTHROPIC_BASE_URL": EP["url"], "ANTHROPIC_AUTH_TOKEN": "lokal",
                 "ANTHROPIC_MODEL": EP["model"], "ANTHROPIC_DEFAULT_HAIKU_MODEL": EP["model"],
                 "ANTHROPIC_SMALL_FAST_MODEL": EP["model"], "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
                 "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(a.output),
                 "CLAUDE_CODE_AUTO_COMPACT_WINDOW": str(a.context)})

    def parse(self, home: Path, out: str) -> dict[str, Any]:
        r: dict[str, Any] = {"steps": 0, "tool_calls": 0, "tool_errors": 0, "input": 0, "output": 0, "text": "", "error": ""}
        for ev in json_lines(out):
            content = (ev.get("message") or {}).get("content")
            blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
            if ev.get("type") == "assistant":
                r["tool_calls"] += sum(b.get("type") == "tool_use" for b in blocks)
            elif ev.get("type") == "user":
                r["tool_errors"] += sum(b.get("type") == "tool_result" and bool(b.get("is_error")) for b in blocks)
            elif ev.get("type") == "result":
                u = ev.get("usage") or {}
                r["steps"] = ev.get("num_turns", 0)
                r["input"] = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                r["output"] = u.get("output_tokens", 0)
                r["text"] = str(ev.get("result", ""))
                if ev.get("is_error"):
                    r["error"] = f"{ev.get('subtype')}: {r['text'][:250]}"
        return r


class Hermes:
    name = "hermes-agent"

    def __init__(self) -> None:
        self.bin = os.environ.get("HERMES_PYTHON", "")
        py = Path(self.bin)
        self.read = [py.parent.parent, py.resolve().parent.parent] if self.bin else []  # venv und sein Python

    def version(self) -> str:
        m = re.search(r"v[\d.]+", quiet_version([self.bin, "-m", "hermes_cli.main", "--version"]))
        return m.group(0)[1:] if m else "?"

    def setup(self, home: Path, prompt: str, a: argparse.Namespace) -> tuple[list[str], dict[str, str]]:
        (home / "hermes").mkdir(parents=True)
        (home / "hermes" / "config.yaml").write_text(
            f'model:\n  default: "{EP["model"]}"\n  provider: "custom"\n  base_url: "{EP["url"]}/v1"\n'
            f'  api_key: "lokal"\n  context_length: {a.context}\n  max_tokens: {a.output}\n', encoding="utf-8")
        return ([self.bin, "-m", "hermes_cli.main", "-z", prompt, "--yolo", "--usage-file", str(home / "usage.json")],
                {"HERMES_HOME": str(home / "hermes"), "OPENAI_API_KEY": "lokal", "OPENAI_BASE_URL": f"{EP['url']}/v1"})

    def parse(self, home: Path, out: str) -> dict[str, Any]:
        r: dict[str, Any] = {"steps": 0, "tool_calls": 0, "tool_errors": 0, "input": 0, "output": 0, "text": out.strip(), "error": ""}
        try:
            u = json.loads((home / "usage.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return r
        r["usage_file"] = u
        r["steps"] = u.get("api_calls", 0)
        r["input"] = u.get("input_tokens", u.get("prompt_tokens", 0))
        r["output"] = u.get("output_tokens", u.get("completion_tokens", 0))
        return r


class Pi:
    """Pi (pi.dev): schlanker Coding-Harness, vier Werkzeuge (read, bash, edit, write), kurzer Systemprompt."""
    name = "pi"

    def __init__(self) -> None:
        self.bin = which("PI_BIN", "pi")
        self.read = [Path(self.bin).resolve().parents[2]] if self.bin else []  # Paketordner samt node_modules

    def version(self) -> str:
        return quiet_version([self.bin, "--version"])

    def setup(self, home: Path, prompt: str, a: argparse.Namespace) -> tuple[list[str], dict[str, str]]:
        agent = home / "pi"
        agent.mkdir(parents=True)
        model = {"id": EP["model"], "name": EP["model"], "reasoning": True, "input": ["text"],
                 "contextWindow": a.context, "maxTokens": a.output}
        (agent / "models.json").write_text(json.dumps({"providers": {"splash": {
            "baseUrl": f"{EP['url']}/v1", "api": "openai-completions", "apiKey": "lokal", "models": [model]}}}, indent=2),
            encoding="utf-8")
        return ([self.bin, "--mode", "json", "--session-dir", str(agent / "sessions"), "--no-mcp", "--no-extensions", "--no-skills",
                 "--no-prompt-templates", "--no-themes", "--model", f"splash/{EP['model']}", "--thinking", a.reasoning, prompt],
                {"PI_CODING_AGENT_DIR": str(agent), "PI_OFFLINE": "1"})

    @staticmethod
    def again(argv: list[str], message: str) -> list[str]:
        """Dieselbe Sitzung mit einer neuen Nachricht fortsetzen (Abgabe-Prüfung): der Aufgabentext steht zuletzt."""
        base = argv[:-1]
        return [*base, *([] if "--continue" in base else ["--continue"]), message]

    def parse(self, home: Path, out: str) -> dict[str, Any]:
        r: dict[str, Any] = {"steps": 0, "tool_calls": 0, "tool_errors": 0, "input": 0, "output": 0, "text": "", "error": ""}
        for ev in json_lines(out):
            if ev.get("type") != "message_end":
                continue
            m = ev.get("message") or {}
            if m.get("role") == "assistant":
                u = m.get("usage") or {}
                r["steps"] += 1
                r["input"] += u.get("input", 0) + u.get("cacheRead", 0) + u.get("cacheWrite", 0)
                r["output"] += u.get("output", 0)
                blocks = [b for b in m.get("content") or [] if isinstance(b, dict)]
                r["tool_calls"] += sum(b.get("type") == "toolCall" for b in blocks)
                text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
                if text:
                    r["text"] = text
                if m.get("stopReason") == "error":
                    r["error"] = str(m.get("errorMessage", ""))[:300]
            elif m.get("role") == "toolResult":
                r["tool_errors"] += bool(m.get("isError"))
        return r


class Diy:
    """Der schlanke DIY-Coder aus dem Repo offline-coder (coder.py), gestartet mit dem Python dieses Repos:
    dieselben Versionen von pydantic-ai und pydantic-ai-harness wie beim Studien-coder, und pytest findet die
    Pakete der Aufgaben. Seine Abgabe-Prüfung läuft im Werkzeug selbst; --no-gate über DIY_ARGS."""
    name = "diy-coder"

    def __init__(self) -> None:
        src = os.environ.get("DIY_CODER", str(Path.home() / "private_repos" / "offline-coder" / "coder.py"))
        self.script = Path(src).resolve()
        self.bin = sys.executable if self.script.is_file() else ""
        self.strategy = os.environ.get("CODER_STRATEGY", "")  # Arbeitsregeln aus einer Datei (autoresearch/)
        self.read = [self.script.parent, *([Path(self.strategy).resolve().parent] if self.strategy else [])]

    def version(self) -> str:
        git = subprocess.run(["git", "-C", str(self.script.parent), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True)
        dirty = subprocess.run(["git", "-C", str(self.script.parent), "status", "--porcelain", self.script.name],
                               capture_output=True, text=True).stdout.strip()
        return (git.stdout.strip() or "?") + ("+lokal" if dirty else "")

    def setup(self, home: Path, prompt: str, a: argparse.Namespace) -> tuple[list[str], dict[str, str]]:
        extra = os.environ.get("DIY_ARGS", "").split()
        return ([self.bin, str(self.script), prompt, "--json", "--base-url", f"{EP['url']}/v1", "--model", EP["model"],
                 "--max-output", str(a.output), "--context", str(a.context), "--max-steps", "100000",
                 "--max-minutes", "1000", *extra],  # Zeit und Schritte begrenzt der Rahmen
                {"PYDANTIC_AI_NO_BANNER": "1", "PYDANTIC_AI_NO_VERSION_CHECK": "1",
                 **({"CODER_STRATEGY": str(Path(self.strategy).resolve())} if self.strategy else {})})

    def parse(self, home: Path, out: str) -> dict[str, Any]:
        r: dict[str, Any] = {"steps": 0, "tool_calls": 0, "tool_errors": 0, "input": 0, "output": 0, "text": out.strip()[-2000:], "error": ""}
        for line in reversed(out.strip().splitlines()):
            try:
                rep = json.loads(line)
            except ValueError:
                continue
            r["usage_file"] = rep
            r["steps"] = rep.get("requests") or 0
            r["input"], r["output"] = rep.get("input_tokens") or 0, rep.get("output_tokens") or 0
            r["tool_calls"] = rep.get("tool_calls") or 0  # alle Versuche, wie bei den anderen Werkzeugen
            r["tool_errors"] = rep.get("failed_tool_calls") or 0
            r["text"] = rep.get("summary") or f"NICHT FERTIG: {rep.get('reason', '')}"
            break
        return r


TOOLS = {"opencode": Opencode, "claude": ClaudeCode, "hermes": Hermes, "pi": Pi, "diy": Diy}


def json_lines(text: str) -> list[dict[str, Any]]:
    rows = []
    for line in text.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if isinstance(ev, dict):
            rows.append(ev)
    return rows


# Am 14.12. holte Claude Code bei shader_fix Playwright per npm nach /tmp und startete dessen Chromium; NO_BROWSER
# sperrt nur die Browser in /Applications. Deshalb für alle Werkzeuge: Netz nur zum eigenen Rechner (Splash), und
# Programme, die wie ein Browser heißen, starten nirgends. Der Befehl browser-check nutzt das installierte Chrome.
NO_NETWORK = ['(deny network-outbound)', '(allow network-outbound (remote ip "localhost:*"))',
              '(allow network-outbound (remote unix-socket))']
NO_FOREIGN_BROWSER = ['(deny process-exec (regex #"/(Chromium|chrome|headless_shell|Google Chrome for Testing|'
                      'chrome-headless-shell|firefox|webkit|MiniBrowser)$"))']


def profile(workdir: Path, home: Path, read: list[Path], browser: bool = False) -> str:
    """Wie harness.sandbox_profile, dazu der eigene Benutzerordner des Laufs und das Programm des Werkzeugs.
    browser: Das Werkzeug darf Chrome starten (für den Befehl browser-check)."""
    real = Path.home().resolve()
    allowed = [workdir, home, *read, Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve(), PS_MODULES.resolve()]
    return "\n".join([
        "(version 1)", "(allow default)", *([] if browser else NO_BROWSER), *NO_NETWORK, *NO_FOREIGN_BROWSER,
        f'(deny file-read-data (subpath "{real}"))', f'(deny file-write* (subpath "{real}"))',
        *(f'(allow file-read-data (subpath "{p}"))' for p in allowed),
        *(f'(allow file-write* (subpath "{p}"))' for p in (workdir, home)),
    ])


def server_requests(log: Path | None, offset: int) -> list[dict[str, float]]:
    if not log:
        return []
    with log.open("rb") as fh:
        fh.seek(offset)
        text = fh.read().decode("utf-8", errors="replace")
    num = lambda s: float(s.replace(",", ""))  # noqa: E731
    return [{"request": num(a), "input": num(b), "cached": num(c), "output": num(d), "ttft_sec": num(e), "tok_per_sec": num(f)}
            for a, b, c, d, e, f in DONE.findall(text)]


def count(text: str) -> dict[str, int]:
    """Zählt aus der letzten Zeile von pytest, wie viele Tests bestanden haben, rot waren oder gar nicht liefen."""
    line = (re.findall(r"^.*\b(?:passed|failed|errors?)\b.* in [\d.]+s.*$", text, re.M) or [""])[-1]
    n = lambda word: int(m.group(1)) if (m := re.search(rf"(\d+) {word}", line)) else 0  # noqa: E731
    return {"passed": n("passed"), "failed": n("failed"), "errors": n("errors?")}


def score_copy(task: Any, folder: Path, limits: Limits) -> dict[str, int]:
    """Die Aufgabentests auf einem Zwischenstand, ohne Rückmeldung an das Werkzeug."""
    out, _ = Sandbox(folder, task, limits, need_secrets=False).check(grounding=False, hidden=True, task_tests_only=True)
    (folder / "bewertung.txt").write_text(out, encoding="utf-8")
    return count(out)


def chrome_shot(url: str, target: Path, root: Path, width: int, height: int) -> bool:
    """Bildschirmfoto mit Chrome ohne Fenster, in der Sandbox des Laufs (die Seite stammt vom Modell)."""
    from browser_probe import chrome_binary
    with tempfile.TemporaryDirectory(prefix="bild-") as tmp:
        argv = [chrome_binary(), "--headless=new", "--no-sandbox", "--use-mock-keychain", f"--user-data-dir={tmp}/profil",
                "--no-first-run", "--disable-extensions", "--hide-scrollbars", f"--window-size={width},{height}",
                "--virtual-time-budget=3000", f"--screenshot={tmp}/bild.png", url]
        try:
            subprocess.run(confine(argv, root, browser=True), env={"PATH": os.environ.get("PATH", ""), "HOME": tmp},
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            shutil.copyfile(f"{tmp}/bild.png", target)
        except (OSError, subprocess.SubprocessError):
            return False
    return True


TERMINAL = ("<!doctype html><meta charset=utf-8><body style='margin:0;background:#11161c'><pre style='margin:0;padding:28px 32px;"
            "font:17px/1.5 Menlo,monospace;color:#d7dde5;white-space:pre-wrap;word-break:break-word'>{}</pre>")
# Vorführung je Aufgabe: Befehle, die das fertige Programm einmal zeigen. Laufen in einer Kopie des Laufordners.
DEMO_CSV = ("Posten;Menge;Preis;Summe\nKabel 5 m;3;2,5;=B2*C2\nSchalter;4;7,99;=B3*C3\nDose;10;1,2;=B4*C4\n;;Netto;=SUMME(D2:D4)\n"
            ";;USt 19 %;\"=RUNDEN(D5*0,19;2)\"\n;;Brutto;=D5+D6\n")
DEMOS: dict[str, list[str]] = {
    "tabelle_stunde": ["cat angebot.csv", "python tabelle.py angebot.csv", "python tabelle.py angebot.csv D7"],
    "raumplan_bug": ["python -c \"from raumplan.plan import Plan; from raumplan.bericht import tagesbericht; "
                     "print(tagesbericht(Plan.aus_datei('daten/buchungen.json')))\""],
    "lager_umbau": ["python -m lager.cli --datei b.json buche A1 50", "python -m lager.cli --datei b.json buche A1 20 --typ aus",
                    "python -m lager.cli --datei b.json buche A1 99 --typ aus", "python -m lager.cli --datei b.json journal"],
    "logstats": ["python logstats.py sample.log"],
    "shop_totals": ["python -c \"from shop.catalog import Catalog; from shop.cart import Cart; from shop.invoice import build_invoice; "
                    "c = Cart(Catalog('data/products.json')); c.add('schraube', 60); c.add('kabel', 1); print(build_invoice(c, discount_percent=5))\""],
}


def terminal_shot(text: str, target: Path, root: Path) -> bool:
    """Text wie in einem Terminal als Bild; die Textfassung liegt als .txt daneben."""
    import html
    lines = text.splitlines()[:110]
    target.with_suffix(".txt").write_text(text, encoding="utf-8")
    page = root / "_terminal.html"
    page.write_text(TERMINAL.format(html.escape("\n".join(lines))), encoding="utf-8")
    try:
        return chrome_shot(page.as_uri(), target, root, 1280, min(3200, 80 + 26 * max(4, sum(1 + len(x) // 115 for x in lines))))
    finally:
        page.unlink(missing_ok=True)


def pictures(task: Any, workdir: Path, home: Path, start_commit: str) -> dict[str, str]:
    """Bilder vom Ergebnis: die Seite (Desktop und Telefon), eine Vorführung des Programms, die Änderungen als Diff."""
    made: dict[str, str] = {}
    env = {"PATH": f"{Path(sys.executable).parent}:/usr/bin:/bin", "HOME": str(workdir), "PYTHONDONTWRITEBYTECODE": "1"}

    def sh(cmd: str, cwd: Path) -> str:
        try:
            r = subprocess.run(confine(["/bin/zsh", "-c", cmd], cwd), cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
            return (r.stdout + r.stderr).rstrip()
        except subprocess.SubprocessError as exc:
            return f"[abgebrochen: {exc}]"

    if (workdir / "index.html").is_file():
        if chrome_shot((workdir / "index.html").as_uri(), home / "seite-1280.png", workdir, 1280, 3200):
            made["seite-1280"] = str(home / "seite-1280.png")
        # Telefon: Ein Chrome-Fenster wird nie schmaler als 500 px. Die Seite läuft deshalb in einem Rahmen von 390 px,
        # mittig im Fenster, und das Bild wird danach auf diese Breite beschnitten.
        frame = workdir / "_telefon.html"
        frame.write_text('<!doctype html><body style="margin:0;background:#fff"><iframe src="index.html" '
                         'style="border:0;display:block;width:390px;height:4200px;margin:0 auto"></iframe>', encoding="utf-8")
        try:
            if chrome_shot(frame.as_uri(), home / "seite-390.png", workdir, 500, 4200):
                subprocess.run(["sips", "--cropToHeightWidth", "4200", "390", str(home / "seite-390.png")],
                               capture_output=True, timeout=60)
                made["seite-390"] = str(home / "seite-390.png")
        finally:
            frame.unlink(missing_ok=True)
    if task.name in DEMOS:
        demo = home / "demo"
        shutil.rmtree(demo, ignore_errors=True)
        shutil.copytree(workdir, demo, symlinks=True, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
        (demo / "angebot.csv").write_text(DEMO_CSV, encoding="utf-8")
        text = "\n\n".join(f"$ {cmd}\n{sh(cmd, demo)}" for cmd in DEMOS[task.name])
        if terminal_shot(text, home / "programm.png", demo):
            made["programm"] = str(home / "programm.png")
    if start_commit:
        sh("git add -A", workdir)
        spec = f"{start_commit} -- . ':!bewertung.txt' ':!pytest.ini' ':!*.pyc'"
        text = sh(f"git diff --cached --stat {spec}", workdir) + "\n\n" + sh(f"git diff --cached --no-color {spec}", workdir)
        (home / "aenderung.diff").write_text(text, encoding="utf-8")
        if terminal_shot(text, home / "aenderung.png", workdir):
            made["aenderung"] = str(home / "aenderung.png")
    return made


# Browser-Prüfung für die fertigen Werkzeuge: derselbe Bericht wie das Werkzeug browser_check des coders, als Befehl.
# Erkenntnis vom 12.12.: shader_fix gelang dem coder ohne Browser in 3 von 6 Läufen, mit browser_check in 6 von 6.
BROWSER_HINWEIS = ("\n\nZum Prüfen im Browser gibt es im Terminal den Befehl `browser-check [--page index.html] [--width 1280] "
                   "[--height 800] [--select SELEKTOR ...]`. " + BROWSER_CHECK)


def browser_command(home: Path) -> Path:
    """Legt den Befehl browser-check in einen eigenen bin-Ordner des Laufs; die Sonde liegt daneben."""
    bin_dir = home / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(PROBE, bin_dir / "browser_probe.py")
    cmd = bin_dir / "browser-check"
    cmd.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{bin_dir / "browser_probe.py"}" . "$@"\n', encoding="utf-8")
    cmd.chmod(0o755)
    return bin_dir


def run_one(tool: Any, task: Any, workdir: Path, limits: Limits, a: argparse.Namespace, version: str) -> dict[str, Any]:
    box = prepare(task, workdir, limits, need_secrets=False)
    workdir = box.root
    # Eigenes Projekt: Sonst sucht das Werkzeug das Git-Repo in den Ordnern darüber, die die Sandbox sperrt.
    # Der Startzustand wird festgehalten, damit sich die Änderungen des Werkzeugs danach als Diff zeigen lassen.
    git = ["git", "-c", "user.name=Rahmen", "-c", "user.email=rahmen@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q"], cwd=workdir, check=True)
    subprocess.run([*git, "add", "-A"], cwd=workdir, check=True)
    subprocess.run([*git, "commit", "-q", "-m", "Startzustand"], cwd=workdir, check=True)
    start_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=workdir, capture_output=True, text=True).stdout.strip()
    home = (workdir.parent / "_werkzeug" / workdir.name).resolve()
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir(parents=True)
    browser = a.browser and task.browser
    prompt = task.prompt + (BROWSER_HINWEIS if browser else "")
    if a.abgabe:  # derselbe Zusatz wie beim coder, als letzter Absatz des Aufgabentexts
        from pai_harness import CODER_EXTRA_HARD
        prompt += "\n\n" + CODER_EXTRA_HARD
    argv, extra = tool.setup(home, prompt, a)
    bin_dir = f"{browser_command(home)}:" if browser else ""
    env = {"PATH": f"{bin_dir}{Path(sys.executable).parent}:{os.environ.get('PATH', '')}", "HOME": str(home),
           "PYTHONDONTWRITEBYTECODE": "1", "TERM": "dumb", "PSModulePath": str(PS_MODULES),
           # Go legt Cache und Module sonst im echten Home an, das die Sandbox sperrt
           "GOCACHE": str(home / "gocache"), "GOPATH": str(home / "go"), "GOTOOLCHAIN": "local", **extra}
    if CONFINED:
        argv = [SANDBOX_EXEC, "-p", profile(workdir, home, tool.read, browser), *argv]
    events, errors = home / "ausgabe.txt", home / "stderr.log"
    offset = a.server_log.stat().st_size if a.server_log else 0
    start, stop = time.time(), "delivered"
    rejected: list[str] = []  # Abgabe-Prüfung: Ausgabe jedes roten Checks
    with events.open("wb") as out, errors.open("wb") as err:
        marks = sorted(s for s in a.marken if s < limits.max_seconds)
        shots = workdir.parent / "_staende" / workdir.name
        shutil.rmtree(shots, ignore_errors=True)
        while True:
            proc = subprocess.Popen(argv, cwd=workdir, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                    start_new_session=True)
            try:
                while True:
                    until = start + (marks[0] if marks else limits.max_seconds)
                    try:
                        code = proc.wait(timeout=max(0.1, until - time.time()))
                        if code != 0:
                            stop = f"exit {code}"
                        break
                    except subprocess.TimeoutExpired:
                        if not marks:
                            stop = f"timeout {limits.max_seconds:.0f}s"
                            break
                        # Zwischenstand: Kopie des Laufordners, bewertet wird sie erst nach dem Lauf
                        shutil.copytree(workdir, shots / f"t{marks.pop(0)}", symlinks=True, ignore_dangling_symlinks=True,
                                        ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "node_modules"))
            finally:  # auch Kindprozesse beenden, die das Werkzeug zurückgelassen hat
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                    time.sleep(2)
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):  # macOS meldet EPERM, wenn nur noch Zombies übrig sind
                    pass
            if not a.abgabe or stop != "delivered":
                break
            # Abgabe-Prüfung wie beim coder (pai_harness verify): derselbe Check, dieselbe Rückmeldung, die pydantic-ai
            # als Wiederholungs-Aufforderung schickt, höchstens 10 Ablehnungen (Agent retries=10).
            check_out, green = box.check()
            if green:
                break
            rejected.append(check_out)
            if len(rejected) > ABGABE_VERSUCHE:
                stop = "retries_exhausted"
                break
            argv = tool.again(argv, f"CHECK ROT: nicht angenommen. Ausgabe des Harness-Checks:\n{check_out}"
                                    "\n\nFix the errors and try again.")
    seconds = round(time.time() - start, 2)
    time.sleep(3)  # der Server schreibt seine letzte Zeile nach dem Ende der Antwort; abgebrochene Anfragen laufen aus

    p = tool.parse(home, events.read_text(encoding="utf-8", errors="replace"))
    req = server_requests(a.server_log, offset)
    if p["error"] and stop == "delivered":
        stop = f"error: {p['error']}"
    if stop == "delivered" and not (p["steps"] or req):
        stop = "keine Antwort"
    m = RunMetrics(harness=f"{tool.name}-{version}", task=task.name, endpoint="splash", model=EP["model"],
                   solved=stop == "delivered", stop_reason=stop, steps=p["steps"] or len(req), tool_calls=p["tool_calls"],
                   tool_errors=p["tool_errors"], retries=p["tool_errors"], confined=CONFINED,
                   prompt_tokens=int(sum(r["input"] for r in req)) if req else p["input"],
                   completion_tokens=int(sum(r["output"] for r in req)) if req else p["output"], latency_sec=seconds)
    score_blind(m, task, workdir, limits)
    if m.solved:
        m.stop_reason = "solved"
    final = count((workdir / "bewertung.txt").read_text(encoding="utf-8", errors="replace"))
    # Zwischenstände nach 10, 20, 40 Minuten: wie viele Aufgabentests bestanden. War das Werkzeug früher fertig, gilt das Ende.
    staende = {str(s): (score_copy(task, shots / f"t{s}", limits)["passed"] if (shots / f"t{s}").is_dir() else final["passed"])
               for s in sorted(x for x in a.marken if x < limits.max_seconds)}
    try:
        bilder = pictures(task, workdir, home, start_commit)
    except Exception as exc:  # Bilder sind Beiwerk: Ein Fehler dort darf die Messreihe nicht abbrechen.
        bilder = {"fehler": repr(exc)}
    return {**m.model_dump(), "tool": tool.name, "tool_version": version, "reasoning": a.reasoning, "output_limit": a.output, "context_limit": a.context, "browser": browser,
            "abgabe_pruefung": a.abgabe, "abgelehnt": len(rejected), "tests": final, "staende": staende,
            "rote_tests": sorted(set(re.findall(r"(?:FAILED|ERROR) \S+::(\S+)", (workdir / "bewertung.txt").read_text(encoding="utf-8", errors="replace")))), "bilder": bilder,
            "tool_reported": {k: p[k] for k in ("steps", "input", "output")}, "usage_file": p.get("usage_file"),
            "last_text": p["text"][-600:],
            "server": {"requests": len(req), "input": sum(r["input"] for r in req), "cached": sum(r["cached"] for r in req),
                       "output": sum(r["output"] for r in req), "max_input": max((r["input"] for r in req), default=0),
                       "first_input": req[0]["input"] if req else 0, "ttft_sec": round(sum(r["ttft_sec"] for r in req), 2),
                       "inputs": [r["input"] for r in req]} if a.server_log else None}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tool", choices=TOOLS, required=True)
    ap.add_argument("--label", required=True, help="Name der Ergebnisdatei und des Ordners unter runs/")
    ap.add_argument("--task", action="append", help=f"Aufgabe (mehrfach möglich); Standard: {', '.join(STANDARD)}")
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--reasoning", default="low", help="reasoning_effort, wie der Server gestartet wurde: none, low, ...")
    ap.add_argument("--output", type=int, default=MAX_OUT, help="Ausgabegrenze je Antwort, die das Werkzeug anfordert")
    ap.add_argument("--context", type=int, default=64_000, help="Kontextgrenze, die das Werkzeug für das Modell annimmt")
    ap.add_argument("--max-seconds", type=float, help="Zeitlimit je Lauf; Standard ist der Wert der Aufgabe")
    ap.add_argument("--server-log", type=Path, help="Log des Splash-Servers: Token je Lauf werden dort gezählt")
    ap.add_argument("--marken", type=lambda s: [int(x) for x in s.split(",") if x], default=[600, 1200, 2400],
                    help="Sekunden, nach denen ein Zwischenstand bewertet wird (nur Aufgaben mit längerem Zeitlimit)")
    ap.add_argument("--browser", action="store_true", help="Browser-Aufgaben: Befehl browser-check und Chrome in der Sandbox")
    ap.add_argument("--abgabe", action="store_true",
                    help="Abgabe-Prüfung wie beim coder: Zusatz im Aufgabentext, Check nach jedem Ende, bei Rot weiter")
    ap.add_argument("--version", action="store_true", help="nur die Version des Werkzeugs ausgeben")
    a = ap.parse_args()
    tool = TOOLS[a.tool]()
    if a.abgabe and not hasattr(tool, "again"):
        raise SystemExit(f"--abgabe gibt es nur für Werkzeuge, deren Sitzung sich fortsetzen lässt, nicht für {a.tool}.")
    if not tool.bin:
        raise SystemExit(f"{a.tool} nicht gefunden: OPENCODE_BIN, CLAUDE_BIN oder HERMES_PYTHON setzen.")
    version = tool.version()
    if a.version:
        print(f"{tool.name} {version}")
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
            limits = Limits(**{**task.limits, **({"max_seconds": a.max_seconds} if a.max_seconds else {})})
            for i in range(1, a.repeat + 1):
                row = run_one(tool, task.model_copy(update={"blind": True}), ROOT / "runs" / a.label / f"{task.name}-{i}",
                              limits, a, version)
                rows.append(row)
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
                s = row["server"] or {}
                print(f"[{a.label}] {task.name} #{i}: {row['stop_reason']}, verborgene Tests "
                      f"{'grün' if row['hidden_green'] else 'ROT'} ({row['tests']['passed']} bestanden, {row['tests']['failed'] + row['tests']['errors']} nicht), "
                      f"{row['steps']} Schritte, {row['tool_calls']} Werkzeug-Aufrufe, "
                      f"{row['latency_sec']} s, Server: {s.get('requests', '-')} Anfragen, Eingabe {s.get('input', '-')}, "
                      f"größte {s.get('max_input', '-')}, Ausgabe {s.get('output', '-')}", flush=True)
    n = len(rows)
    print(f"\n{sum(r['solved'] for r in rows)} von {n} gelöst, {sum(r['silent_wrong'] for r in rows)} still falsch, "
          f"Ø {sum(r['latency_sec'] for r in rows) / n:.1f} s über alle Läufe\nEinzelwerte: {out}")


if __name__ == "__main__":
    main()
