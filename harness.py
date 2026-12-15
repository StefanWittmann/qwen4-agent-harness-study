"""Agent-Harness für Qwen4: eigener Tool-Loop, Pydantic v2, echte Verifikation, Vergleich oMLX gegen Splash.

Zwei Aufgabensätze (--suite):
  legacy  harness.txt (der alte Harness-Entwurf) wird als legacy_harness.py in eine Sandbox kopiert, dazu je eine
          Testdatei aus tasks/test_*.py. Das Modell muss legacy_harness.py reparieren.
  hard    tasks/<name>/ mit task.toml, repo/ (Startzustand) und hidden/ (Tests, die nur der Check sieht): Fehler über
          mehrere Dateien, Fehler ohne passenden Test, Neubau nach Spezifikation, ein selbst gebautes Websuche-Tool.
Fertig ist das Modell erst, wenn der Harness selbst seinen Check grün sieht.

    uv run harness.py run --endpoint omlx            # alle Aufgaben gegen oMLX
    uv run harness.py splash-serve                   # splash-m1 starten (eigenes Terminal, SPLASH_MODEL_DIR setzen)
    uv run harness.py run --endpoint splash
    uv run harness.py compare results/omlx.jsonl results/splash.jsonl
    uv run harness.py run --endpoint omlx --harness pai   # derselbe Lauf mit pydantic-ai-harness (pai_harness.py)

Anbindung: requests auf {LLM_URL}/v1/chat/completions, Bearer LLM_API_KEY, Denken aus.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

load_dotenv()

ROOT = Path(__file__).resolve().parent
ENDPOINTS: dict[str, dict[str, Any]] = {
    "omlx": {
        "url": os.environ.get("LLM_URL", "http://127.0.0.1:11434"),
        "model": os.environ.get("LLM_MODEL", "Qwen4-35B-A3B-oQ4e-mtp"),
        "key": os.environ.get("LLM_API_KEY", ""),
        "extra": {"chat_template_kwargs": {"enable_thinking": False}, "thinking_budget": 0},
    },
    "splash": {  # Port, Modellname und Denken-aus-Feld wie in splash/README.md
        "url": os.environ.get("SPLASH_URL", "http://127.0.0.1:8000"),
        "model": os.environ.get("SPLASH_MODEL", "mlx-community/Qwen4-35B-A3B-oQ4e-mtp"),
        "key": os.environ.get("SPLASH_API_KEY", ""),
        # Denken standardmäßig aus; SPLASH_REASONING=low|medium|high schaltet es für einen Vergleichslauf ein.
        "extra": {"reasoning_effort": os.environ.get("SPLASH_REASONING", "none")},
    },
    # Claude Haiku über Azure Foundry (Anthropic-Bereitstellung), Messages API. Nur für die pydantic-ai-Harnesse.
    # AZURE_ANTHROPIC_URL: https://<konto>.services.ai.azure.com/anthropic. Schlüssel aus AZURE_ANTHROPIC_KEY oder zur
    # Laufzeit per az, wenn AZURE_RESOURCE_GROUP und AZURE_AI_ACCOUNT gesetzt sind.
    "azure-haiku": {
        "vendor": "anthropic",
        "url": os.environ.get("AZURE_ANTHROPIC_URL", ""),
        "model": os.environ.get("AZURE_ANTHROPIC_MODEL", "claude-haiku-5-5"),
        "key": os.environ.get("AZURE_ANTHROPIC_KEY", ""),
        "key_cmd": ["az", "cognitiveservices", "account", "keys", "list", "-g", os.environ["AZURE_RESOURCE_GROUP"],
                    "-n", os.environ["AZURE_AI_ACCOUNT"], "--query", "key1", "-o", "tsv"]
        if os.environ.get("AZURE_RESOURCE_GROUP") and os.environ.get("AZURE_AI_ACCOUNT") else None,
        "tokens_per_minute": 300_000,  # Grenze der Bereitstellung bei Azure
        "extra": {},
    },
}
# Claude Sonnet 5.5, gleiche Bereitstellungsart, aber nur 80.000 Tokens und 80 Anfragen pro Minute.
ENDPOINTS["azure-sonnet"] = {**ENDPOINTS["azure-haiku"],
                             "model": os.environ.get("AZURE_SONNET_MODEL", "claude-sonnet-5-5"),
                             "tokens_per_minute": 80_000}

SYSTEM_PROMPT = (  # Aufgabensatz hard: kein Lösungsweg vorgegeben, gilt für jeden Harness
    "Du bist ein Engineering-Agent in einem Arbeitsverzeichnis und arbeitest ausschließlich über Tools.\n"
    "Verschaffe dir zuerst einen Überblick über die Dateien. Reproduziere ein Problem, bevor du es behebst, und "
    "prüfe deine Arbeit mit eigenen Befehlen und Tests.\n"
    "Wenn du fertig bist, melde das Endergebnis über das Abschluss-Tool. Der Harness prüft dann selbst, auch mit "
    "Tests, die du nicht siehst, und lehnt ab, solange sein Check rot ist.\n"
    "Scheitert ein Aufruf, lies die Fehlermeldung und ändere deinen Ansatz. Wiederhole nie denselben Aufruf unverändert."
)
TOOLS_HINT = (  # nur bei Aufgaben mit tools = true; {use} beschreibt, wie der jeweilige Harness das Tool aufruft
    "\nEigene Tools: Lege tools/<name>.py an mit `class Args(BaseModel)` (pydantic) für die Argumente, "
    "`def run(args: Args) -> str` und einem String `DESCRIPTION`. register_tool(name) prüft die Datei und schaltet "
    "das Tool frei. {use} Es läuft in einem eigenen Prozess; nur dort sind die Schlüssel der Aufgabe gesetzt."
)
LEGACY_SYSTEM_PROMPT = (
    "Du bist ein Engineering-Agent in einem Sandbox-Verzeichnis und arbeitest ausschließlich über Tools.\n"
    "Ablauf: Tests mit run_command laufen lassen, Datei lesen, gezielt mit edit_file ändern, wieder prüfen.\n"
    "Testdateien sind schreibgeschützt. Wenn pytest grün ist, rufe finish auf. Der Harness prüft dann selbst nach "
    "und lehnt ab, solange der Check rot ist.\n"
    "Scheitert ein Aufruf, lies die Fehlermeldung und ändere deinen Ansatz. Wiederhole nie denselben Aufruf unverändert."
)
TASK_PROMPT = (
    "In legacy_harness.py steckt ein Fehler, den `pytest -q` sichtbar macht. "
    "Finde die Ursache und behebe sie in legacy_harness.py."
)
CHECK = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
PROBE = ROOT / "browser_probe.py"
BROWSER_CHECK = (  # Beschreibung des Tools browser_check, für jeden Harness gleich
    "Lädt eine HTML-Seite der Sandbox in einem echten Browser ohne Fenster und meldet als JSON: errors und warnings "
    "(Konsole, Skriptfehler, nicht geladene Dateien, Shader-Fehler), je Canvas Größe, colors (Zahl verschiedener Farben, "
    "1 = einfarbig) und moved (Anteil der Bildpunkte, die sich in 1 s geändert haben, 0 = Standbild), dazu je Selektor "
    "aus select, ob das Element sichtbar ist und wovon es verdeckt wird (covered_by)."
)

# Sandbox für Befehle (macOS): Im Benutzerordner darf ein Befehl nur den Laufordner lesen und schreiben, dazu die
# Python-Installation lesen. Ohne das las Qwen4 per `python3 -c` verborgene Tests und Referenzlösung aus tasks/.
SANDBOX_EXEC = "/usr/bin/sandbox-exec"
CONFINED = sys.platform == "darwin" and Path(SANDBOX_EXEC).exists()
# pytest sucht seine Konfiguration in allen Ordnern über dem Testordner und scheitert an der gesperrten pyproject.toml
# des Repos. Eine pytest.ini im Laufordner beendet die Suche dort. Sie wird vor jedem Check neu geschrieben.
PYTEST_INI = ("pytest.ini", "[pytest]\n# Vom Harness angelegt, bitte nicht ändern.\n")


# Browser darf nur der Harness starten (Abnahme und browser_check). Im ersten Durchgang von shader_fix startete das
# Modell über die Shell selbst Chrome und Edge: Auf dem Schreibtisch erschienen Schlüsselbund-Fenster, die Befehle
# hingen, und der Vergleich "ohne Browser" war keiner. `open` und `osascript` starten Programme außerhalb der Sandbox.
NO_BROWSER = ['(deny process-exec (regex #"^/Applications/(Google Chrome|Chromium|Microsoft Edge|Safari|Firefox|'
              'Brave Browser|Arc|Opera|Vivaldi)[^/]*\\.app/"))',
              '(deny process-exec (literal "/usr/bin/open"))', '(deny process-exec (literal "/usr/bin/osascript"))']


# PowerShell-Module des Benutzers (Pester für die PowerShell-Aufgaben): lesbar in der Sandbox, sonst nichts im Home.
PS_MODULES = Path.home() / ".local" / "share" / "powershell" / "Modules"


def sandbox_profile(root: Path, browser: bool = False) -> str:
    home = Path.home().resolve()
    readable = [root.resolve(), Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve(), PS_MODULES.resolve()]
    return "\n".join([
        "(version 1)", "(allow default)", *([] if browser else NO_BROWSER),
        f'(deny file-read-data (subpath "{home}"))', f'(deny file-write* (subpath "{home}"))',
        *(f'(allow file-read-data (subpath "{p}"))' for p in readable),
        f'(allow file-write* (subpath "{root.resolve()}"))',
    ])


def confine(argv: list[str], root: Path, browser: bool = False) -> list[str]:
    """argv unter sandbox-exec; ohne sandbox-exec (nicht macOS) unverändert. browser: darf einen Browser starten."""
    return [SANDBOX_EXEC, "-p", sandbox_profile(root, browser), *argv] if CONFINED else argv


# --------------------------------------------------------------------------- Schemas
class Limits(BaseModel):
    max_steps: int = 25
    max_total_tokens: int = 300_000
    max_seconds: float = 600
    keep_full_outputs: int = 4  # so viele letzte Tool-Ausgaben bleiben ungekürzt im Verlauf
    # Ausgabe-Tokens pro Antwort, für alle Harnesse gleich. Groß genug, dass eine Datei in einem Aufruf passt:
    # Bei 4096 schnitt der Server Module mittendrin ab, und pydantic-ai brach dann den ganzen Lauf ab.
    max_output_tokens: int = 16384
    output_chars: int = 4000


class ReadFileArgs(BaseModel):
    path: str = Field(description="Relativer Pfad in der Sandbox")


class WriteFileArgs(BaseModel):
    path: str = Field(description="Relativer Pfad in der Sandbox")
    content: str = Field(description="Vollständiger neuer Dateiinhalt")


class EditFileArgs(BaseModel):
    path: str = Field(description="Relativer Pfad in der Sandbox")
    old: str = Field(min_length=1, description="Exakter Textausschnitt, der genau einmal in der Datei vorkommt")
    new: str = Field(description="Ersatztext")


class RunCommandArgs(BaseModel):
    command: str = Field(description="Ein erlaubter Befehl ohne Shell-Operatoren, z. B. 'pytest -q'")
    timeout_sec: int = Field(default=60, ge=1, le=120)


class RegisterToolArgs(BaseModel):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,40}$", description="Name des Tools; die Datei ist tools/<name>.py")


class BrowserCheckArgs(BaseModel):
    page: str = Field(default="index.html", description="HTML-Datei in der Sandbox")
    width: int = Field(default=1280, ge=320, le=2560, description="Breite des Fensters in px (Telefon: 390)")
    height: int = Field(default=800, ge=320, le=2000, description="Höhe des Fensters in px")
    select: list[str] = Field(default=[], max_length=10, description="CSS-Selektoren, deren Sichtbarkeit geprüft wird")


class FinishArgs(BaseModel):
    """Finales Ergebnis. Wird nur angenommen, wenn der echte Check grün ist."""
    root_cause: str = Field(min_length=1, description="Gefundene Ursache; bei einem Neubau die wichtigste Entscheidung")
    summary: str = Field(min_length=1, description="Knappe Zusammenfassung der Änderung")


class Grounding(BaseModel):
    """Zusatzprüfung: Das selbst gebaute Tool lief erfolgreich, und die Antwortdatei nennt eine URL aus seinen Treffern."""
    tool: str
    file: str


class Task(BaseModel):
    name: str
    suite: str = "hard"
    prompt: str
    files: dict[str, Path] = {}  # Pfad in der Sandbox -> Quelle; der Startzustand
    protected: dict[str, Path] = {}  # schreibgeschützt und vor jedem Check zurückkopiert (sichtbare Tests)
    hidden: dict[str, Path] = {}  # nur während des Checks in der Sandbox (verborgene Tests)
    commands: list[str] = ["pytest", "ruff", "ls", "grep"]
    tools: bool = False  # darf das Modell eigene Tools bauen und registrieren?
    env: list[str] = []  # Namen von Schlüsseln, die nur der Prozess eines eigenen Tools bekommt
    grounding: Grounding | None = None
    browser: bool = False  # die verborgenen Tests laden die Seite in Chrome; der Check legt browser_probe.py dazu
    browser_tool: bool = False  # das Modell bekommt das Tool browser_check und sieht damit seine Seite (--browser)
    limits: dict[str, float] = {}  # überschreibt die Standardwerte von Limits
    # Freie Aufgabe (agent.py): keine vorbereiteten Tests. Der Check sind die eigenen Tests des Modells und eine
    # allgemeine Prüfung jeder HTML-Seite im Hauptordner im Browser.
    free: bool = False
    blind: bool = False  # realistisch: der Check vor der Abgabe kennt die verborgenen Tests nicht (--blind)


class RunMetrics(BaseModel):
    harness: str = "own"  # own = Loop in dieser Datei; pai und coder-* = pai_harness.py
    task: str
    endpoint: str
    model: str
    solved: bool = False
    first_pass: bool = False  # gelöst und schon der erste finish-Check war grün
    stop_reason: str = ""
    steps: int = 0
    tool_calls: int = 0
    tool_calls_until_solved: int | None = None
    retries: int = 0  # Fehlerereignisse, nach denen weitergearbeitet wurde (Summe der vier Zähler darunter)
    tool_errors: int = 0  # ungültige Argumente, abgelehnte Pfade/Befehle, blinde Wiederholungen
    failed_checks: int = 0  # finish bei rotem Check
    lost_tool_calls: int = 0  # Tool-Markup als Text oder HTTP 500 statt tool_calls (oMLX #5972)
    rate_limited: int = 0  # HTTP 429 (Azure), vom SDK mit Retry-After wiederholt
    paced_sec: float = 0.0  # Wartezeit der Drosselung vor Anfragen (Azure)
    text_replies: int = 0  # Antwort ganz ohne Tool-Aufruf
    truncated_replies: int = 0  # Antwort an max_output_tokens abgeschnitten (soll nie vorkommen)
    blind_repeats: int = 0  # identischer Aufruf nach Fehler, ohne dass sich etwas geändert hat
    failed_commands: int = 0  # run_command mit Exit-Code != 0 (rote Tests beim Arbeiten, kein Fehlerereignis)
    custom_tool_calls: int = 0  # Aufrufe selbst gebauter Tools
    confined: bool = False  # Befehle liefen unter sandbox-exec (Lesen und Schreiben nur im Laufordner)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_sec: float = 0.0
    llm_sec: float = 0.0
    report: FinishArgs | None = None
    # Realistischer Modus (--blind): Abgabe gegen sichtbare und eigene Tests, die verborgenen Tests laufen erst danach
    blind: bool = False
    delivered: bool | None = None  # der Harness hat das Ergebnis angenommen (eigener Check grün)
    hidden_green: bool | None = None  # verborgene und sichtbare Aufgabentests nach dem Lauf grün, ohne Rückmeldung
    silent_wrong: bool = False  # angenommen, aber die verborgenen Tests sind rot: ein still falsches Ergebnis
    # coder-verify: unabhängiger Testautor, Abnahmetests als Hinweis
    acceptance_tests: int = 0
    acceptance_hints: int = 0  # wie oft rote Abnahmetests gemeldet wurden (höchstens einmal)
    acceptance_red_at_delivery: list[str] = []  # bei der angenommenen Abgabe noch rote Abnahmetests
    helper_steps: int = 0  # Anfragen des Testautors (in steps nicht enthalten, in Tokens schon)


# --------------------------------------------------------------------------- Sandbox-Tools
class ToolError(Exception):
    pass


class Repeated(ToolError):
    """Ein gelungener Aufruf wurde unverändert wiederholt; er gilt nicht als gescheitert."""


def clip(text: str, limit: int) -> str:
    """Anfang und Ende behalten: bei pytest steht die Zusammenfassung am Schluss."""
    if len(text) <= limit:
        return text
    half = (limit - 40) // 2
    return f"{text[:half]}\n…[{len(text) - 2 * half} Zeichen gekürzt]…\n{text[-half:]}"


SECRETS: dict[str, str] = {}
TOOL_RUNNER = r"""
import importlib.util, json, sys
from pydantic import BaseModel
mode, path = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("custom_tool", path)
mod = importlib.util.module_from_spec(spec)
sys.modules["custom_tool"] = mod
spec.loader.exec_module(mod)
Args, run = getattr(mod, "Args", None), getattr(mod, "run", None)
if not (isinstance(Args, type) and issubclass(Args, BaseModel) and callable(run)):
    sys.exit("Das Modul braucht `class Args(BaseModel)` und `def run(args: Args) -> str`.")
if mode == "describe":
    text = str(getattr(mod, "DESCRIPTION", "") or mod.__doc__ or "").strip()[:500]
    print(json.dumps({"description": text, "parameters": Args.model_json_schema()}))
else:
    print(run(Args.model_validate_json(sys.stdin.read())))
"""


def secret(name: str, required: bool = True) -> str:
    """Holt einen Schlüssel aus der Umgebung und entfernt ihn dort, damit ihn kein Kindprozess des Harness erbt."""
    if name in os.environ:
        SECRETS[name] = os.environ.pop(name)
    if required and not SECRETS.get(name):
        raise SystemExit(f"Die Aufgabe braucht {name} in der Umgebung oder in .env.")
    return SECRETS.get(name, "")


class Sandbox:
    COMMANDS = {"pytest": [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"],
                "ruff": [sys.executable, "-m", "ruff"], "ls": ["ls"], "grep": ["grep"], "python": [sys.executable]}

    def __init__(self, root: Path, task: Task, limits: Limits, need_secrets: bool = True):
        self.root, self.task, self.limits = root.resolve(), task, limits
        self.commands = {c: self.COMMANDS[c] for c in task.commands}
        self.env = {"PATH": os.environ.get("PATH", ""), "HOME": str(self.root), "PYTHONDONTWRITEBYTECODE": "1",
                    "PSModulePath": str(PS_MODULES)}
        self.secrets = {n: secret(n, need_secrets) for n in task.env}
        self.custom: dict[str, dict[str, Any]] = {}  # registrierte eigene Tools: Name -> Beschreibung und Schema
        self.custom_log: list[dict[str, Any]] = []  # jeder Aufruf eines eigenen Tools, ungekürzt

    def redact(self, text: str) -> str:
        for value in self.secrets.values():
            if value:
                text = text.replace(value, "***")
        return text

    def path(self, rel: str) -> Path:
        target = (self.root / rel).resolve()
        if target != self.root and self.root not in target.parents:
            raise ToolError(f"Pfad verlässt die Sandbox: {rel}")
        return target

    def writable(self, rel: str) -> Path:
        target = self.path(rel)
        if target.relative_to(self.root).as_posix() in self.task.protected:
            raise ToolError(f"{rel} ist schreibgeschützt (Testdatei). Ändere den Code, nicht den Test.")
        if target.relative_to(self.root).as_posix() == PYTEST_INI[0]:
            raise ToolError(f"{rel} ist schreibgeschützt (vom Harness angelegt).")
        return target

    def read_file(self, a: ReadFileArgs) -> str:
        target = self.path(a.path)
        if not target.is_file():
            raise ToolError(f"Keine Datei: {a.path}. Vorhanden: {sorted(p.name for p in self.root.iterdir())}")
        return self.redact(clip(target.read_text(encoding="utf-8", errors="replace"), 20_000))

    def write_file(self, a: WriteFileArgs) -> str:
        target = self.writable(a.path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(a.content, encoding="utf-8")
        return f"OK: {a.path} geschrieben ({len(a.content)} Zeichen)"

    def edit_file(self, a: EditFileArgs) -> str:
        target = self.writable(a.path)
        if not target.is_file():
            raise ToolError(f"Keine Datei: {a.path}")
        text = target.read_text(encoding="utf-8")
        count = text.count(a.old)
        if count != 1:
            raise ToolError(f"'old' kommt {count}-mal in {a.path} vor, nötig ist genau 1. Lies die Datei und "
                            "nimm einen exakten, eindeutigen Ausschnitt samt Einrückung.")
        target.write_text(text.replace(a.old, a.new), encoding="utf-8")
        return f"OK: {a.path} geändert"

    def run_command(self, a: RunCommandArgs) -> tuple[str, bool]:
        try:
            argv = shlex.split(a.command)
        except ValueError as exc:
            raise ToolError(f"Befehl nicht lesbar: {exc}") from exc
        if any(re.match(r"\d*[<>]|[;&|]{1,2}$", token) for token in argv):
            raise ToolError("Shell-Operatoren (; | & < >) gibt es nicht: Befehle laufen ohne Shell. Ein Befehl pro Aufruf.")
        if argv[:1] == ["python3"]:
            argv[0] = "python"
        if argv[:3] == ["python", "-m", "pytest"]:
            argv = ["pytest", *argv[3:]]
        if not argv or argv[0] not in self.commands:
            raise ToolError(f"Befehl nicht erlaubt: {a.command!r}. Erlaubt: {', '.join(self.commands)}")
        if argv[0] != "python":  # python kann ohnehin alles lesen; die Pfadprüfung gilt den festen Befehlen
            for arg in argv[1:]:
                if arg.startswith(("/", "~")) or ".." in arg:
                    raise ToolError(f"Argument zeigt aus der Sandbox: {arg}")
        return self._run(self.commands[argv[0]] + argv[1:], a.timeout_sec)

    def browser_check(self, a: BrowserCheckArgs) -> str:
        """Lädt die Seite in Chrome und gibt den Bericht der Sonde zurück. Die Sonde läuft als -c: Ihre Datei liegt
        außerhalb des Laufordners und ist unter sandbox-exec nicht lesbar."""
        if not self.task.browser_tool:
            raise ToolError("In diesem Lauf gibt es kein Browser-Tool.")
        return clip(self._probe(a), 6000)

    def _probe(self, a: BrowserCheckArgs) -> str:
        self.path(a.page)
        argv = [sys.executable, "-c", PROBE.read_text(encoding="utf-8"), ".", "--page", a.page,
                "--width", str(a.width), "--height", str(a.height), *(x for s in a.select for x in ("--select", s))]
        try:
            proc = subprocess.run(confine(argv, self.root, browser=True), cwd=self.root, env=self.env,
                                  capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired as exc:
            raise ToolError("Browser: Timeout nach 90s") from exc
        if proc.returncode != 0:
            raise ToolError(clip(proc.stderr.strip() or proc.stdout, 1500))
        return proc.stdout

    def free_check(self, grounding: bool = True) -> tuple[str, bool]:
        """Abnahme einer freien Aufgabe: eigene Tests des Modells (keine Tests sind kein Fehler), dann jede HTML-Seite
        im Hauptordner im Browser, am Desktop und am Telefon. Das prüft nur, was ohne Kenntnis der Aufgabe prüfbar ist."""
        (self.root / PYTEST_INI[0]).write_text(PYTEST_INI[1], encoding="utf-8")
        out, ok = self._run(CHECK, 120)
        if not ok and not out.startswith("EXIT_CODE: 5"):  # 5 = keine Tests gefunden
            return out, False
        problems = []
        for page in sorted(p.name for p in self.root.glob("*.html")):
            for label, width, height in (("Desktop", 1280, 800), ("Telefon", 390, 844)):
                try:
                    r = json.loads(self._probe(BrowserCheckArgs(page=page, width=width, height=height)))
                except ToolError as exc:
                    problems.append(f"{page} ({label}): {exc}")
                    continue
                where = f"{page} ({label})"
                problems += [f"{where}: Fehler in der Konsole: {clip(e, 1500)}" for e in r["errors"]]
                problems += [f"{where}: Warnung in der Konsole: {clip(w, 600)}" for w in r["warnings"]]
                if r["scroll_width"] > r["viewport"]["width"]:
                    problems.append(f"{where}: Die Seite ist {r['scroll_width']} px breit und lässt sich quer scrollen.")
                for i, c in enumerate(r["canvases"]):
                    if not c["shown"]:
                        problems.append(f"{where}: Canvas {i + 1} ist nicht sichtbar ({c['width']}x{c['height']}).")
                    elif c.get("colors", 2) <= 1:
                        problems.append(f"{where}: Canvas {i + 1} ist einfarbig, dort wird nichts gezeichnet.")
        if problems:
            return "BROWSER-PRÜFUNG ROT:\n" + "\n".join(problems), False
        if grounding and self.task.grounding and (problem := self.grounded()):
            return f"ZUSATZPRÜFUNG ROT: {problem}", False
        return "Eigene Tests und Browser-Prüfung grün.", True

    def register_tool(self, a: RegisterToolArgs) -> str:
        if not self.task.tools:
            raise ToolError("In dieser Aufgabe sind eigene Tools nicht freigeschaltet.")
        if a.name in TOOL_ARGS:
            raise ToolError(f"Der Name '{a.name}' ist vergeben.")
        if not (self.root / "tools" / f"{a.name}.py").is_file():
            raise ToolError(f"tools/{a.name}.py fehlt. Schreibe die Datei zuerst.")
        out, ok = self._tool("describe", a.name)
        if not ok:
            raise ToolError(f"tools/{a.name}.py lässt sich nicht laden:\n{clip(out, 1500)}")
        self.custom[a.name] = json.loads(out.strip().splitlines()[-1])
        return (f"OK: Tool '{a.name}' ist registriert und ab jetzt aufrufbar. Parameter: "
                f"{json.dumps(self.custom[a.name]['parameters'].get('properties', {}), ensure_ascii=False)}")

    def call_tool(self, name: str, raw_args: str) -> tuple[str, bool]:
        """Führt ein registriertes eigenes Tool aus. Die Datei wird bei jedem Aufruf neu geladen."""
        out, ok = self._tool("call", name, raw_args)
        ok = ok and not out.lstrip().startswith(("FEHLER", "ERROR"))
        self.custom_log.append({"tool": name, "ok": ok, "output": out})
        return clip(out if ok else f"FEHLER im Tool {name}:\n{out}", self.limits.output_chars), ok

    def _tool(self, mode: str, name: str, stdin: str = "") -> tuple[str, bool]:
        try:
            argv = confine([sys.executable, "-c", TOOL_RUNNER, mode, f"tools/{name}.py"], self.root)
            proc = subprocess.run(argv, cwd=self.root,
                                  env={**self.env, **self.secrets}, input=stdin, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            return "Timeout nach 60s", False
        ok = proc.returncode == 0
        return self.redact(proc.stdout if ok else f"{proc.stdout}\n{proc.stderr}".strip()), ok

    def check(self, grounding: bool = True, hidden: bool | None = None, task_tests_only: bool = False,
              skip: tuple[str, ...] = ()) -> tuple[str, bool]:
        """Der echte Check: geschützte Dateien zurückkopieren, verborgene Tests dazulegen, pytest, wieder entfernen.

        hidden: verborgene Tests dazulegen; Standard ist ja, außer im realistischen Modus (task.blind).
        task_tests_only: nur die Tests der Aufgabe (sichtbar und verborgen), nicht die eigenen des Modells.
        skip: geschützte Testdateien, die dabei nicht zählen (coder-verify: die Abnahmetests des Testautors).
        """
        if self.task.free:
            return self.free_check(grounding)
        hidden = not self.task.blind if hidden is None else hidden
        (self.root / PYTEST_INI[0]).write_text(PYTEST_INI[1], encoding="utf-8")
        for rel, source in self.task.protected.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, self.root / rel)
        laid = self.task.hidden if hidden else {}
        try:
            for rel, source in laid.items():
                (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, self.root / rel)
            paths = [rel for rel in [*self.task.protected, *laid] if Path(rel).name.startswith("test_") and rel not in skip]
            if task_tests_only and not paths:  # die Aufgabe hat keine eigenen Tests (Neubau nach Spezifikation)
                out, ok = "Die Aufgabe hat keine eigenen Tests.", True
            else:
                out, ok = self._run(CHECK + paths if task_tests_only else CHECK, 120, browser=bool(laid) and self.task.browser)
        finally:
            for rel in laid:
                (self.root / rel).unlink(missing_ok=True)
        if ok and grounding and self.task.grounding and (problem := self.grounded()):
            return f"{out}\nZUSATZPRÜFUNG ROT: {problem}", False
        return out, ok

    def grounded(self) -> str:
        g = self.task.grounding
        hits = [c["output"] for c in self.custom_log if c["tool"] == g.tool and c["ok"]]
        if not hits:
            return f"Das Tool {g.tool} wurde noch nicht erfolgreich über den Harness aufgerufen."
        if not (self.root / g.file).is_file():
            return f"{g.file} fehlt."
        answer = (self.root / g.file).read_text(encoding="utf-8", errors="replace")
        urls = {u.rstrip(".,;:") for u in re.findall(r"https?://[^\s)\]>\"'|]+", "\n".join(hits))}
        if not any(u in answer for u in urls):
            return f"{g.file} nennt keine URL aus den Treffern von {g.tool}."
        return ""

    def _run(self, argv: list[str], timeout: int, browser: bool = False) -> tuple[str, bool]:
        try:
            proc = subprocess.run(confine(argv, self.root, browser), cwd=self.root, env=self.env, capture_output=True, text=True,
                                  timeout=timeout)
        except subprocess.TimeoutExpired:
            return f"FEHLER: Timeout nach {timeout}s", False
        out = f"EXIT_CODE: {proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        return self.redact(clip(out, self.limits.output_chars)), proc.returncode == 0


TOOL_ARGS: dict[str, tuple[type[BaseModel], str]] = {
    "read_file": (ReadFileArgs, "Liest eine Datei aus der Sandbox."),
    "write_file": (WriteFileArgs, "Schreibt eine Datei vollständig neu. Für kleine Änderungen edit_file nehmen."),
    "edit_file": (EditFileArgs, "Ersetzt einen exakten, eindeutigen Textausschnitt in einer Datei."),
    "run_command": (RunCommandArgs, "Führt einen dieser Befehle in der Sandbox aus: {commands}."),
    "browser_check": (BrowserCheckArgs, BROWSER_CHECK),
    "register_tool": (RegisterToolArgs, "Prüft tools/<name>.py und schaltet es als neues Tool frei."),
    "finish": (FinishArgs, "Abschluss-Tool: meldet die Aufgabe als gelöst. Der Harness führt dann selbst seinen Check aus."),
}


def tool_schemas(box: Sandbox) -> list[dict[str, Any]]:
    """Die Tool-Liste für die nächste Anfrage: die festen Tools und alles, was das Modell bisher registriert hat."""
    def entry(name: str, desc: str, params: dict[str, Any]) -> dict[str, Any]:
        return {"type": "function", "function": {"name": name, "description": desc, "parameters": params}}

    fixed = [entry(name, desc.format(commands=", ".join(box.commands)), model.model_json_schema())
             for name, (model, desc) in TOOL_ARGS.items()
             if (name != "register_tool" or box.task.tools) and (name != "browser_check" or box.task.browser_tool)]
    return fixed + [entry(name, spec["description"] or f"Selbst gebautes Tool {name}", spec["parameters"])
                    for name, spec in box.custom.items()]


# --------------------------------------------------------------------------- Modellaufruf
def chat(ep: dict[str, Any], messages: list[dict[str, Any]], tools: list[dict[str, Any]],
         max_tokens: int) -> requests.Response:
    return requests.post(f"{ep['url']}/v1/chat/completions", timeout=600,
                         headers={"Authorization": f"Bearer {ep['key']}"} if ep["key"] else {},
                         json={"model": ep["model"], "temperature": 0.2, "max_tokens": max_tokens, "messages": messages,
                               "tools": tools, "tool_choice": "auto", **ep["extra"]})


def shorten_old_outputs(messages: list[dict[str, Any]], keep: int) -> None:
    tool_msgs = [m for m in messages if m["role"] == "tool"]
    for m in tool_msgs[:-keep] if keep else tool_msgs:
        m["content"] = clip(m["content"], 500)


# --------------------------------------------------------------------------- Loop
def load_tasks() -> list[Task]:
    tasks = [Task(name=t.stem.removeprefix("test_"), suite="legacy", prompt=TASK_PROMPT,
                  files={"legacy_harness.py": ROOT / "harness.txt"},
                  protected={"conftest.py": ROOT / "tasks" / "conftest.py", t.name: t})
             for t in sorted((ROOT / "tasks").glob("test_*.py"))]
    for config in sorted((ROOT / "tasks").glob("*/task.toml")):
        folder = config.parent

        def tree(sub: str) -> dict[str, Path]:
            return {p.relative_to(folder / sub).as_posix(): p for p in sorted((folder / sub).rglob("*"))
                    if p.is_file() and "__pycache__" not in p.parts}

        spec = tomllib.loads(config.read_text(encoding="utf-8"))
        files = tree("repo")
        probe = {PROBE.name: PROBE} if spec.get("browser") else {}
        tasks.append(Task(name=folder.name, files=files, hidden={**tree("hidden"), **probe},
                          protected={rel: files[rel] for rel in spec.pop("protected", [])}, **spec))
    return tasks


def system_prompt(task: Task, use: str = "Danach steht es unter seinem Namen als Tool bereit.") -> str:
    if task.suite == "legacy":
        return LEGACY_SYSTEM_PROMPT
    return SYSTEM_PROMPT + (TOOLS_HINT.format(use=use) if task.tools else "")


def prepare(task: Task, workdir: Path, limits: Limits, need_secrets: bool = True) -> Sandbox:
    """Frische Sandbox mit dem Startzustand der Aufgabe. Der Check muss rot starten."""
    shutil.rmtree(workdir, ignore_errors=True)
    workdir.mkdir(parents=True)
    for rel, source in task.files.items():
        (workdir / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, workdir / rel)
    box = Sandbox(workdir, task, limits, need_secrets)
    if not task.free and box.check(hidden=True)[1]:
        raise SystemExit(f"Aufgabe {task.name}: Check ist schon vor dem Lauf grün, es gibt nichts zu tun.")
    return box


def run_task(task: Task, endpoint: str, workdir: Path, limits: Limits) -> RunMetrics:
    ep = ENDPOINTS[endpoint]
    m = RunMetrics(task=task.name, endpoint=endpoint, model=ep["model"], confined=CONFINED)
    box = prepare(task, workdir, limits)

    messages: list[dict[str, Any]] = [{"role": "system", "content": system_prompt(task)},
                                      {"role": "user", "content": task.prompt}]
    failed: dict[str, str] = {}  # Signatur gescheiterter Aufrufe -> Fehlertext, bis sich eine Datei ändert
    done: dict[str, int] = {}  # Signatur gelungener Befehle -> Nummer des Tool-Aufrufs, bis sich eine Datei ändert
    warned = False
    changed_since_check = True
    start = time.perf_counter()

    def nudge(text: str) -> None:
        messages.append({"role": "user", "content": text})

    while not m.solved:
        if m.steps >= limits.max_steps:
            m.stop_reason = "max_steps"
        elif m.prompt_tokens + m.completion_tokens >= limits.max_total_tokens:
            m.stop_reason = "token_budget"
        elif time.perf_counter() - start >= limits.max_seconds:
            m.stop_reason = "time_budget"
        if m.stop_reason:
            break
        m.steps += 1
        if not warned and (limits.max_steps - m.steps < 5 or time.perf_counter() - start > 0.85 * limits.max_seconds
                           or m.prompt_tokens + m.completion_tokens > 0.85 * limits.max_total_tokens):
            warned = True  # sonst prüft das Modell weiter, bis das Budget weg ist, ohne je abzuschließen
            nudge(f"Hinweis des Harness: Dein Budget ist fast aufgebraucht (noch {limits.max_steps - m.steps + 1} "
                  "Schritte). Bringe die Arbeit jetzt in einen prüfbaren Zustand und rufe das Abschluss-Tool auf. "
                  "Ist der Check rot, bekommst du seine Ausgabe zurück.")
        shorten_old_outputs(messages, limits.keep_full_outputs)

        t0 = time.perf_counter()
        resp = chat(ep, messages, tool_schemas(box), limits.max_output_tokens)
        m.llm_sec += time.perf_counter() - t0
        if resp.status_code == 500:  # oMLX: invalid_tool_call, der Server konnte den Aufruf nicht lesen
            m.lost_tool_calls += 1
            nudge("Dein letzter Tool-Aufruf war für den Server nicht lesbar. Sende ihn erneut als regulären Tool-Aufruf.")
            continue
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage") or {}
        m.prompt_tokens += usage.get("prompt_tokens") or 0
        m.completion_tokens += usage.get("completion_tokens") or 0
        msg = data["choices"][0]["message"]
        content, calls = msg.get("content") or "", msg.get("tool_calls") or []

        if data["choices"][0].get("finish_reason") == "length":  # an max_output_tokens abgeschnitten
            m.truncated_replies += 1  # Teil-Aufrufe nicht ausführen: ihre Argumente sind unvollständig
            nudge(f"Deine letzte Antwort wurde nach {limits.max_output_tokens} Ausgabe-Tokens abgeschnitten und "
                  "nicht ausgeführt. Teile große Inhalte auf: Datei erst anlegen, dann mit edit_file ergänzen.")
            continue

        if not calls:
            if any(tag in content for tag in ("<tool_call", "<function", "<invoke", "function_calls")):
                m.lost_tool_calls += 1
            else:
                m.text_replies += 1
            messages.append({"role": "assistant", "content": content})
            nudge("Das war kein Tool-Aufruf. Antworte nur mit einem regulären Tool-Aufruf; zum Abschließen finish.")
            continue

        messages.append({"role": "assistant", "content": content, "tool_calls": [
            {"id": c["id"], "type": "function",
             "function": {"name": c["function"]["name"], "arguments": c["function"].get("arguments") or "{}"}}
            for c in calls]})

        for c in calls:
            m.tool_calls += 1
            name, raw = c["function"]["name"], c["function"].get("arguments") or "{}"
            signature = f"{name}:{raw}"
            ok = False
            try:
                if name not in TOOL_ARGS and name not in box.custom:
                    raise ToolError(f"Unbekanntes Tool '{name}'. Vorhanden: {', '.join([*TOOL_ARGS, *box.custom])}")
                if signature in failed:
                    m.blind_repeats += 1
                    raise ToolError("Derselbe Aufruf ist schon gescheitert und seitdem hat sich keine Datei geändert:\n"
                                    f"{clip(failed[signature], 600)}\nÄndere erst etwas oder wähle einen anderen Aufruf.")
                if signature in done and m.tool_calls - done[signature] <= limits.keep_full_outputs:
                    m.blind_repeats += 1  # das Ergebnis steht noch ungekürzt im Verlauf
                    raise Repeated("Derselbe Aufruf lief gerade erst, und seitdem hat sich keine Datei geändert: Das "
                                    "Ergebnis wäre dasselbe und steht oben. Wähle einen anderen Schritt.")
                if name in box.custom:
                    json.loads(raw)
                    m.custom_tool_calls += 1
                    result, ok = box.call_tool(name, raw)
                    if ok:
                        changed_since_check = True
                        done[signature] = m.tool_calls
                    else:
                        m.tool_errors += 1
                        failed[signature] = result
                    messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})
                    continue
                args = TOOL_ARGS[name][0].model_validate(json.loads(raw))
                if name == "finish":
                    if not changed_since_check:
                        m.blind_repeats += 1
                        raise ToolError("Seit dem letzten roten Check wurde keine Datei geändert. Erst reparieren.")
                    result, ok = box.check()
                    changed_since_check = False
                    if ok:
                        m.solved, m.report = True, args
                        m.first_pass = m.failed_checks == 0
                        m.tool_calls_until_solved = m.tool_calls
                        result = "CHECK GRÜN: angenommen."
                    else:
                        m.failed_checks += 1
                        result = f"CHECK ROT: nicht angenommen. Ausgabe des Harness-Checks:\n{result}"
                elif name == "run_command":
                    result, ok = box.run_command(args)
                    if ok:
                        done[signature] = m.tool_calls
                    else:
                        m.failed_commands += 1
                        failed[signature] = result
                else:
                    result, ok = getattr(box, name)(args), True
                    if name not in ("read_file", "browser_check"):
                        failed.clear()
                        done.clear()
                        changed_since_check = True
            except ValidationError as exc:
                m.tool_errors += 1
                problems = "; ".join(f"{'.'.join(map(str, e['loc'])) or 'argumente'}: {e['msg']}" for e in exc.errors())
                result = f"FEHLER: Ungültige Argumente für {name}: {problems}"
                failed[signature] = result
            except (ToolError, json.JSONDecodeError) as exc:
                m.tool_errors += 1
                result = f"FEHLER: {exc}"
                if not isinstance(exc, Repeated):
                    failed.setdefault(signature, result)
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})
            if m.solved:
                break

    m.retries = m.tool_errors + m.failed_checks + m.lost_tool_calls + m.text_replies + m.truncated_replies
    m.latency_sec = round(time.perf_counter() - start, 2)
    m.llm_sec = round(m.llm_sec, 2)
    m.stop_reason = m.stop_reason or "solved"
    (workdir / "transcript.json").write_text(json.dumps(messages, ensure_ascii=False, indent=1), encoding="utf-8")
    return m


# --------------------------------------------------------------------------- Auswertung
def summarize(label: str, rows: list[RunMetrics]) -> dict[str, Any]:
    solved = [r for r in rows if r.solved]

    def mean(values: list[float]) -> float | None:
        return round(sum(values) / len(values), 1) if values else None

    return {"label": label, "läufe": len(rows), "gelöst": len(solved),
            "still falsch": sum(r.silent_wrong for r in rows) if any(r.blind for r in rows) else "-",
            "first-run-pass": f"{100 * sum(r.first_pass for r in rows) / len(rows):.0f} %" if rows else "-",
            "tool-calls bis lösung": mean([r.tool_calls_until_solved for r in solved]),
            "retries": mean([r.retries for r in rows]),
            "tokens/gelöst": mean([r.prompt_tokens + r.completion_tokens for r in solved]),
            "sek/gelöst": mean([r.latency_sec for r in solved])}


def table(rows: list[dict[str, Any]]) -> str:
    cols = list(rows[0])
    width = {c: max(len(c), *(len(str(r[c])) for r in rows)) for c in cols}
    lines = [" | ".join(c.ljust(width[c]) for c in cols), "-|-".join("-" * width[c] for c in cols)]
    lines += [" | ".join(str(r[c]).ljust(width[c]) for c in cols) for r in rows]
    return "\n".join(lines)


def cmd_run(a: argparse.Namespace) -> None:
    tasks = [t for t in load_tasks() if (t.name in a.task if a.task else t.suite == a.suite)]
    if not tasks:
        raise SystemExit("Keine passende Aufgabe gefunden.")
    suite = "" if all(t.suite == "legacy" for t in tasks) else "hard-"
    label = a.label or (suite + "blind-" * a.blind + "browser-" * a.browser
                        + (a.endpoint if a.harness == "own" else f"{a.harness}-{a.endpoint}"))
    runner = run_task
    if a.harness == "own" and ENDPOINTS[a.endpoint].get("vendor") == "anthropic":
        raise SystemExit("Der eigene Loop spricht nur das OpenAI-Format; für Claude --harness coder o. ä. nehmen.")
    if a.harness != "own":
        from functools import partial

        from pai_harness import run_task as pai_run_task
        runner = partial(pai_run_task, variant=a.harness)
    cli = {"max_steps": a.max_steps, "max_total_tokens": a.max_tokens, "max_seconds": a.max_seconds}
    out = ROOT / "results" / f"{label}.jsonl"
    out.parent.mkdir(exist_ok=True)
    rows: list[RunMetrics] = []
    # Mit --task wird angehängt und weitergezählt: Ein Nachlauf einzelner Aufgaben überschrieb sonst die Ergebnisdatei
    # und die Laufordner früherer Läufe desselben Labels (so gingen am 9.12. vier Zeilen von Haiku verloren).
    append = bool(a.task) and out.exists()
    with out.open("a" if append else "w", encoding="utf-8") as fh:
        for task in tasks:
            limits = Limits(**{**task.limits, **{k: v for k, v in cli.items() if v is not None}})
            run_as = task.model_copy(update={"blind": a.blind, "browser_tool": a.browser})
            done = [int(p.name.rsplit("-", 1)[1]) for p in (ROOT / "runs" / label).glob(f"{task.name}-*")
                    if p.name.rsplit("-", 1)[1].isdigit()] if append else []
            first = max(done, default=0) + 1
            for i in range(first, first + a.repeat):
                workdir = ROOT / "runs" / label / f"{task.name}-{i}"
                m = runner(run_as, a.endpoint, workdir, limits)
                if a.blind:
                    score_blind(m, task, workdir, limits)
                rows.append(m)
                fh.write(m.model_dump_json() + "\n")
                fh.flush()
                print(f"[{label}] {task.name} #{i}: {m.stop_reason}, first_pass={m.first_pass}, tool_calls={m.tool_calls}, "
                      f"retries={m.retries}, tokens={m.prompt_tokens + m.completion_tokens}, {m.latency_sec}s", flush=True)
    print(f"\n{table([summarize(label, rows)])}\n\nEinzelwerte: {out}")


def score_blind(m: RunMetrics, task: Task, workdir: Path, limits: Limits) -> None:
    """Realistischer Modus: Nach dem Lauf entscheiden die Tests der Aufgabe, ohne dass das Modell davon erfährt.

    Gelöst heißt: Der Harness hat das Ergebnis angenommen (eigener Check grün) und die Aufgabentests sind grün.
    Die Zusatzprüfung (grounding) gehört zum eigenen Check und ist mit `delivered` schon erfüllt.
    """
    out, ok = Sandbox(workdir, task, limits, need_secrets=False).check(grounding=False, hidden=True,
                                                                       task_tests_only=True)
    (workdir / "bewertung.txt").write_text(out, encoding="utf-8")
    m.blind, m.delivered, m.hidden_green = True, m.solved, ok
    m.solved = m.delivered and ok
    m.silent_wrong = m.delivered and not ok
    m.first_pass = m.solved and m.failed_checks == 0
    m.tool_calls_until_solved = m.tool_calls if m.solved else None


def cmd_selftest(a: argparse.Namespace) -> None:
    """Prüft die Aufgaben ohne Modell: Der Check ist am Start rot und mit der Referenzlösung aus solution/ grün."""
    for task in (t for t in load_tasks() if t.suite == a.suite and (not a.task or t.name in a.task)):
        box = prepare(task, ROOT / "runs" / "_selftest" / task.name, Limits(), need_secrets=False)  # bricht ab, wenn grün
        solution = ROOT / "tasks" / task.name / "solution"
        for source in (p for p in sorted(solution.rglob("*")) if p.is_file() and "__pycache__" not in p.parts):
            target = box.root / source.relative_to(solution)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        live = ""
        if task.grounding and all(box.secrets.values()):  # echter Aufruf des Referenz-Tools, wenn der Schlüssel da ist
            box.register_tool(RegisterToolArgs(name=task.grounding.tool))
            hit, ok = box.call_tool(task.grounding.tool, json.dumps({"query": "aktuelle stabile Python-Version"}))
            url = re.search(r"https?://[^\s)\]>\"'|]+", hit)
            (box.root / task.grounding.file).write_text(f"Quelle: {url.group(0) if url else ''}\n", encoding="utf-8")
            live = f", Live-Aufruf {'ok' if ok else 'FEHLER: ' + hit[:200]}"
        out, green = box.check(grounding=bool(live))
        note = "" if live or not task.grounding else ", Live-Teil übersprungen (Schlüssel fehlt)"
        print(f"{task.name}: Start rot, Referenz {'grün' if green else 'ROT'}{live}{note}")
        if not green:
            print(out)


def cmd_compare(a: argparse.Namespace) -> None:
    summaries, detail = [], []
    for path in map(Path, a.files):
        rows = [RunMetrics.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        summaries.append(summarize(path.stem, rows))
        detail += [{"label": path.stem, "task": r.task, "ende": r.stop_reason, "first_pass": r.first_pass,
                    "tool-calls": r.tool_calls, "retries": r.retries, "verlorene calls": r.lost_tool_calls,
                    "blinde wdh.": r.blind_repeats, "tokens": r.prompt_tokens + r.completion_tokens,
                    "sek": r.latency_sec} for r in rows]
    print(table(summaries), "\n\n" + table(sorted(detail, key=lambda d: (d["task"], d["label"]))))


def cmd_splash_serve(a: argparse.Namespace) -> None:
    """Startet splash-m1 mit einem vorbereiteten Modellordner (SPLASH_MODEL_DIR, siehe docs/STUDIE.md)."""
    drafts = sorted((Path.home() / ".cache/huggingface/hub/models--RadixArk--Qwen4-35B-A3B-Dflash2/snapshots").glob("*"))
    # Für andere Quants einen eigenen Ordner setzen, dazu SPLASH_MODEL, z. B. mlx-community/Qwen4-35B-A3B-oQ6e-mtp
    model_dir = Path(os.environ.get("SPLASH_MODEL_DIR", ""))
    if not os.environ.get("SPLASH_MODEL_DIR") or not model_dir.is_dir() or not drafts:
        raise SystemExit(f"SPLASH_MODEL_DIR ({model_dir}) oder DFlash2-Draft fehlt, siehe docs/STUDIE.md")
    os.execvp("splash-m1", ["splash-m1", "serve", "--model", ENDPOINTS["splash"]["model"], "--model-dir", str(model_dir),
                            "--draft-model", str(drafts[-1]), "--offline", "--language-only",
                            # Ein Harness schickt immer nur eine Anfrage; 128K reichen für jeden Lauf. Der schnelle
                            # Messmodus von autoresearch/ lässt mehrere Läufe gleichzeitig zu (SPLASH_PARALLEL).
                            "--max-concurrent-requests", os.environ.get("SPLASH_PARALLEL", "1"), "--max-context", "128K", "--idle-release", "30m"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    run = sub.add_parser("run", help="Aufgaben gegen einen Endpoint laufen lassen")
    run.add_argument("--endpoint", choices=ENDPOINTS, default="omlx")
    run.add_argument("--harness", choices=["own", "pai", "coder", "coder-opt", "coder-tuned", "coder-robust", "coder-verify"], default="own",
                     help="own = eigener Loop; pai = pydantic-ai-harness-Bausteine; coder = Coder(); coder-opt = Coder abgespeckt; "
                          "coder-tuned = Coder mit Kürzen, Schleifenerkennung und Restbudget; coder-robust = coder-tuned plus "
                          "frühe Abgabe und Spezifikation vor Testkorrektur; coder-verify = coder-tuned plus unabhängiger Testautor "
                          "(Abnahmetests als Hinweis)")
    run.add_argument("--label", help="Name der Ergebnisdatei (Standard: Endpoint)")
    run.add_argument("--suite", choices=["legacy", "hard"], default="legacy",
                     help="legacy = drei Reparaturen an harness.txt; hard = tasks/<name>/ (Ergebnisdatei mit Vorsatz hard-)")
    run.add_argument("--task", action="append", help="nur diese Aufgabe, z. B. exit_codes (mehrfach möglich)")
    run.add_argument("--repeat", type=int, default=1)
    run.add_argument("--blind", action="store_true",
                     help="realistisch: Abgabe ohne verborgene Tests, die laufen erst danach ohne Rückmeldung "
                          "(Ergebnisdatei mit Vorsatz blind-)")
    run.add_argument("--browser", action="store_true",
                     help="das Modell bekommt das Tool browser_check und sieht seine Seite in Chrome "
                          "(Ergebnisdatei mit Vorsatz browser-)")
    run.add_argument("--max-steps", type=int, help=f"Standard {Limits().max_steps} oder der Wert der Aufgabe")
    run.add_argument("--max-tokens", type=int, help=f"Standard {Limits().max_total_tokens} oder der Wert der Aufgabe")
    run.add_argument("--max-seconds", type=float, help=f"Standard {Limits().max_seconds:.0f} oder der Wert der Aufgabe")
    run.set_defaults(func=cmd_run)
    cmp_ = sub.add_parser("compare", help="Ergebnisdateien nebeneinanderstellen")
    cmp_.add_argument("files", nargs="+")
    cmp_.set_defaults(func=cmd_compare)
    st = sub.add_parser("selftest", help="Aufgaben eines Satzes ohne Modell prüfen: Start rot, Referenzlösung grün")
    st.add_argument("--suite", default="hard", help="hard (Standard) oder mini (kleine Aufgaben für autoresearch)")
    st.add_argument("--task", action="append", help="nur diese Aufgabe (mehrfach möglich)")
    st.set_defaults(func=cmd_selftest)
    sub.add_parser("splash-serve", help="Splash-Server aus dem splash-Repo starten").set_defaults(func=cmd_splash_serve)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
