"""Dieselben Aufgaben wie harness.py, aber Loop und Tools kommen von pydantic-ai-harness.

Zusammengesetzt aus den Bausteinen, aus denen auch `Coder` besteht (FileSystem, Shell, ClearToolResults,
RepairToolArguments, DetectLoops), mit denselben Grenzen wie der eigene Harness: Dateien nur im Lauf-Ordner,
Tests schreibgeschützt, nur pytest/ruff/ls/grep, keine Shell-Operatoren. `Coder()` selbst lässt die Shell offen.

Sechs Varianten (--harness):
  pai          die Bausteine einzeln, mit den engen Grenzen des eigenen Harness
  coder        `Coder()` wie ausgeliefert (nur repo_context aus, sonst läse er die CLAUDE.md dieses Repos mit der Lösung)
  coder-opt    `Coder` abgespeckt für diese Aufgabe: keine Unter-Agenten, kein Bild-Handling, kurze Shell-Ausgaben
  coder-tuned  `Coder` wie ausgeliefert plus drei Bausteine der Bibliothek gegen die Fehlschläge mit Qwen4:
               Verlauf ab 20.000 Tokens kürzen, gleiche Aufrufe melden, Restbudget anzeigen
  coder-robust coder-tuned plus zwei Arbeitsregeln (früh abgeben, Spezifikation vor Testkorrektur) und Hinweisen
               abhängig vom Verlauf (SystemReminders): spät noch nicht abgegeben, gerade einen Test geändert
  coder-verify coder-tuned plus ein unabhängiger Testautor: Er schreibt vorab Abnahmetests aus der Aufgabe (jedes
               Zitat prüft der Harness), rote Abnahmetests meldet der Harness bei der ersten Abgabe einmal; angenommen
               wird über die Tests der Aufgabe. Dazu eine erzwungene Zwischenabgabe bei 50 % der Schritte
Bei den Coder-Varianten nimmt die Shell jeden Befehl an, und Testdateien sind nicht schreibgeschützt (der Check kopiert
die Originale zurück). Alle Varianten führen Befehle unter sandbox-exec aus (harness.confine): Im Benutzerordner
sind nur der Laufordner und die Python-Installation lesbar.

Das Ergebnis ist ein FinishArgs; ein output_validator führt den echten Check aus und lehnt per ModelRetry ab,
solange er rot ist. Aufruf über: uv run harness.py run --harness pai --endpoint omlx
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
import json
import os
import re
import shutil
import asyncio
import subprocess
from collections import deque
import sys
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai import Agent, ModelRetry, RunContext, UsageLimits, capture_run_messages
from pydantic_ai.capabilities import LocalWorkspace
from pydantic_ai.workspaces.local import LocalWorkspaceBackend
from pydantic_ai.exceptions import ModelHTTPError, RunTimedOut, UnexpectedModelBehavior, UsageLimitExceeded
from pydantic_ai.messages import (ModelMessagesTypeAdapter, ModelRequest, ModelResponse, RetryPromptPart, TextPart,
                                  ToolCallPart, ToolReturnPart)
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.anthropic import AnthropicProvider
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai_harness import ClearToolResults, DetectLoops, FileSystem, ReportRemainingBudget, Shell, ToolOutputLimits
from pydantic_ai_harness.coder import Coder
from pydantic_ai_harness.repair_tool_arguments import RepairToolArguments
from pydantic_ai_harness.shell._toolset import ShellToolset
from pydantic_ai_harness.system_reminders import SystemReminders
from pydantic_ai_harness.tool_output_limits import Band, Truncate
from pydantic_ai_harness.wrap_up_at_limits import WrapUpAtLimits

from pydantic import BaseModel, Field, ValidationError

from harness import (BROWSER_CHECK, CHECK, CONFINED, ENDPOINTS, PYTEST_INI, TOOLS_HINT, BrowserCheckArgs, FinishArgs, Limits,
                     RegisterToolArgs, RunMetrics, Task, ToolError, confine, prepare, system_prompt)

INSTRUCTIONS = (  # Aufgabensatz legacy; der Satz hard nimmt harness.SYSTEM_PROMPT
    "Du bist ein Engineering-Agent in einem Arbeitsverzeichnis und arbeitest ausschließlich über Tools.\n"
    "Ablauf: Tests mit run_command laufen lassen (erlaubt sind pytest, ruff, ls, grep), Datei lesen, gezielt "
    "ändern, wieder prüfen.\n"
    "Testdateien sind schreibgeschützt. Wenn pytest grün ist, gib das Endergebnis ab. Der Harness prüft dann selbst "
    "nach und lehnt ab, solange der Check rot ist.\n"
    "Scheitert ein Aufruf, lies die Fehlermeldung und ändere deinen Ansatz. Wiederhole nie denselben Aufruf unverändert."
)
CODER_EXTRA = (  # Coder bringt seine eigene Anleitung mit; das hier kommt nur dazu
    "Die Testdateien nicht ändern. Dein Endergebnis wird nur angenommen, wenn der pytest-Check des Harness grün ist."
)
CODER_EXTRA_FREE = (  # freie Aufgabe (agent.py): keine verborgenen Tests, die Abnahme ist allgemein
    "Dein Endergebnis wird nur angenommen, wenn der Check des Harness grün ist: deine eigenen Tests (pytest, falls du "
    "welche schreibst) und für jede HTML-Seite im Hauptordner eine Prüfung im Browser am Desktop (1280 px) und am "
    "Telefon (390 px): keine Fehler und Warnungen in der Konsole, kein Querscrollen, kein leerer Canvas. Die Tools in "
    "tools/ sind schon freigeschaltet; rufe sie mit use_tool(name, args) auf."
)
CODER_EXTRA_HARD = (
    "Dein Endergebnis wird nur angenommen, wenn der Check des Harness grün ist; er nutzt auch Tests, die du nicht "
    "siehst. Vorhandene Testdateien nicht ändern, eigene Tests darfst du ergänzen."
)
USE_TOOL = "Rufe es danach mit use_tool(name, args) auf."
CODER_ROBUST = (  # coder-robust: zwei Arbeitsregeln gegen die Fehlschläge von coder-tuned, nicht an eine Aufgabe gebunden
    "\nSo arbeitest du zuverlässig:\n"
    "- Gib das Endergebnis ab, sobald deine eigenen Prüfungen grün sind, nicht erst am Ende. Der Check des Harness "
    "prüft dann mit Tests, die du nicht siehst, und meldet dir genau, was noch fehlt; danach arbeitest du weiter. "
    "Eine rote Abgabe kostet nur einen Schritt und ist die verlässlichste Rückmeldung, die du bekommst.\n"
    "- Widersprechen sich ein eigener Test und dein Code, lies zuerst die Aufgabe oder Spezifikation an genau dieser "
    "Stelle nach. Ändere den Test nur, wenn sie es so verlangt; sonst ist der Code falsch."
)
REMIND_SUBMIT = ("Du hast {used} von {limit} Schritten verbraucht und noch nichts abgegeben. Gib das Endergebnis "
                 "jetzt ab, auch wenn du unsicher bist: Der Check zeigt dir, was fehlt, und du hast dann noch "
                 "{left} Schritte, um es zu beheben.")
REMIND_TEST = ("Du hast gerade eine Testdatei geändert. Steht das so in der Aufgabe oder Spezifikation? Wenn nicht, "
               "nimm die Änderung zurück und korrigiere den Code statt des Tests.")


def robust_reminders(output_tool: str = "final_result", start: float = 0.4, every: int = 5) -> SystemReminders:
    """Hinweise abhängig vom Verlauf: spät noch nicht abgegeben, oder gerade einen Test geändert.

    In allen vier gescheiterten logstats-Läufen von coder-tuned glich Qwen4 Code und eigene Tests bis Schritt 38-40
    aneinander an und gab erst dann ab; für die Rückmeldung der verborgenen Tests blieb kein Schritt.
    """
    state = {"last_submit_note": -every}

    def calls(ctx: RunContext[Any]) -> list[tuple[int, str, str]]:
        out, n = [], 0
        for msg in ctx.messages:
            if isinstance(msg, ModelResponse):
                n += 1
                for part in msg.parts:
                    if isinstance(part, ToolCallPart):
                        args = part.args if isinstance(part.args, str) else json.dumps(part.args, ensure_ascii=False)
                        out.append((n, part.tool_name, args))
        return out

    def touches_test(name: str, args: str) -> bool:
        if name in ("write_file", "edit_file"):
            try:
                path = json.loads(args).get("path", "")
            except (ValueError, AttributeError):
                return False
            return Path(path).name.startswith("test_") or Path(path).name == "conftest.py"
        if name == "shell":  # Tests über die Shell umschreiben, etwa mit python - <<EOF ... open("test_x.py", "w")
            try:
                cmd = str(json.loads(args).get("command", ""))
            except (ValueError, AttributeError):
                cmd = args
            return "test_" in cmd and any(w in cmd for w in ('"w"', "'w'", "write_text", "sed -i", "> test_"))
        return False

    def remind(ctx: RunContext[Any]) -> str | None:
        history = calls(ctx)
        notes = []
        last_step = history[-1][0] if history else 0
        def path(a: str) -> str:
            try:
                return str(json.loads(a).get("path", ""))
            except (ValueError, AttributeError):
                return ""
        before = {path(a) for step, n, a in history if step < last_step and n in ("write_file", "edit_file")}
        # Ein eigener Test darf angelegt werden; der Hinweis gilt erst, wenn ein Test danach geändert wird.
        if any(touches_test(n, a) and not (n == "write_file" and path(a) not in before)
               for step, n, a in history if step == last_step):
            notes.append(REMIND_TEST)
        limit = ctx.usage_limits.request_limit if ctx.usage_limits else None
        used = ctx.usage.requests
        submitted = any(n == output_tool for _, n, _ in history)
        if limit and not submitted and used >= start * limit and used - state["last_submit_note"] >= every:
            state["last_submit_note"] = used
            notes.append(REMIND_SUBMIT.format(used=used, limit=limit, left=limit - used - 1))
        return "\n\n".join(notes) or None

    return SystemReminders(dynamic_reminders=[remind])
MARKUP = ("<tool_call", "<function", "<invoke", "function_calls")


# --------------------------------------------------------------------------- coder-verify
# Grundsatz: prüfen durch Ausführen, nicht durch Urteilen. Eine erste Fassung hatte Schlichter, Einsprüche, ein Review
# mit Belegen und einen Rückfall auf den letzten grünen Stand; in fünf Versuchen auf dem Satz hard gingen vier der fünf
# Fehlschläge auf diese Prüfschichten selbst zurück (README, "Realistisch prüfen"). Geblieben ist: ein unabhängiger
# Testautor, dessen Zitate der Harness mechanisch prüft, und ein einmaliger Hinweis auf rote Abnahmetests.
CHECKPOINT_PROMPT = (
    "Zwischenabgabe: In diesem Schritt ist nur das Abgabe-Tool verfügbar. Gib dein Endergebnis jetzt ab, so wie es "
    "gerade ist. Der Harness prüft es und meldet dir, was noch fehlt; danach arbeitest du mit allen Tools weiter."
)


@dataclass
class SubmitCheckpoints(WrapUpAtLimits):
    """Erzwingt eine Abgabe an festen Punkten des Schrittbudgets, wenn seit dem vorigen Punkt keine kam.

    Nutzt den Mechanismus von WrapUpAtLimits: In dieser Anfrage ist nur das Abgabe-Tool aufrufbar. Ein roter Check
    kommt als Retry zurück, danach stehen wieder alle Tools bereit. Grund: Qwen4 gab nicht freiwillig ab, solange Tests
    rot waren, und prüfte richtigen Code bis zum Schrittlimit. Im blinden Modus verrät die Abgabe nichts über
    verborgene Tests.
    """

    prompt: str = CHECKPOINT_PROMPT
    timeout_margin: float | None = None  # nur Schritte; das Zeitende übernimmt das WrapUpAtLimits von Coder
    at: tuple[float, ...] = (0.5,)
    output_tool: str = "final_result"
    id: str | None = field(default="submit_checkpoints", kw_only=True)  # eigene id, sonst ersetzt Coders sie
    _done: set = field(default_factory=set, init=False, repr=False, compare=False)
    _forced: set = field(default_factory=set, init=False, repr=False, compare=False)  # Antworten, die erzwungen waren

    def _wrap_up_reason(self, ctx: RunContext[Any], messages: list[Any]) -> Any:
        limit = ctx.usage_limits.request_limit if ctx.usage_limits else None
        if not limit:
            return None
        due = [f for f in self.at if ctx.usage.requests >= f * limit and f not in self._done]
        if not due:
            return None
        self._done.update(due)
        previous = max([0.0] + [f for f in self.at if f < min(due)])
        step = 0
        for msg in messages:
            if isinstance(msg, ModelResponse):
                step += 1
                if step > previous * limit and step not in self._forced and any(
                        isinstance(p, ToolCallPart) and p.tool_name == self.output_tool for p in msg.parts):
                    return None  # seit dem vorigen Punkt freiwillig abgegeben
        self._forced.add(ctx.usage.requests + 1)  # die erzwungene Abgabe selbst zählt nicht als freiwillige
        return "request_limit"


ACCEPTANCE = "test_abnahme.py"
AUTHOR_STEPS = 20

AUTHOR_INSTRUCTIONS = (
    "Du bist Testautor. Ein anderer Agent wird die Aufgabe unten umsetzen; du schreibst vorher die Abnahmetests, "
    "an denen sein Ergebnis gemessen wird. Den Code schreibst du nicht und änderst keine vorhandene Datei.\n"
    f"- Lies die Aufgabe und alle Dateien, die sie beschreiben. Schreibe die Tests in die Datei {ACCEPTANCE} im "
    "Arbeitsverzeichnis (pytest, nur Standardbibliothek und pydantic).\n"
    "- Teste nur, was die Aufgabe ausdrücklich verlangt, mit konkreten Werten, die du Zeichen für Zeichen "
    "nachgerechnet hast. Setze alles, was der getestete Ablauf sonst braucht (etwa Umgebungsvariablen mit "
    "monkeypatch), damit ein Test nur an der geprüften Stelle scheitern kann. "
    "Was nicht eindeutig festgelegt ist, testest du nicht.\n"
    "- Jeder Test enthält mindestens eine Kommentarzeile `# SPEC: \"...\"` mit einem wörtlichen Zitat (mindestens "
    "acht Zeichen) aus der Aufgabe oder einer ihrer Dateien, das genau diese Erwartung festlegt. Der Harness prüft "
    "jedes Zitat.\n"
    "- Mindestens drei Tests. Das zu testende Modul gibt es eventuell noch nicht; die Tests dürfen beim Import scheitern.\n"
    "- Gib danach das Ergebnis ab."
)
VERIFY_RULES = (
    f"\nAbnahmetests: {ACCEPTANCE} hat ein unabhängiger Testautor vorab aus der Aufgabe geschrieben; jeder Test "
    "zitiert die Stelle, die er prüft (`# SPEC:`). Ändere die Datei nicht, der Harness setzt sie zurück. Sie sind ein "
    "Hinweis, kein Urteil: Auch der Testautor kann sich irren.\n"
    "- Ist ein Abnahmetest rot, lies die zitierte Stelle und entscheide, ob dein Code oder der Test falsch ist.\n"
    "- Gib das Endergebnis ab, sobald dein Code der Aufgabe entspricht. Bei der ersten Abgabe nennt dir der Harness "
    "rote Abnahmetests noch einmal; eine Abgabe danach wird angenommen, wenn die Tests der Aufgabe grün sind."
)
ACCEPTANCE_HINT = (
    "HINWEIS, noch nicht angenommen: Die Tests der Aufgabe sind grün, aber diese Abnahmetests des Testautors sind rot. "
    "Prüfe jeden an der zitierten Stelle. Ist dein Code falsch, korrigiere ihn. Ist der Test falsch, gib unverändert "
    "erneut ab: Die nächste Abgabe wird angenommen, wenn die Tests der Aufgabe grün sind.\n"
)


class AuthorReport(BaseModel):
    """Abnahmetests fertig. Wird nur angenommen, wenn die Datei kompiliert und jedes Zitat stimmt."""
    zusammenfassung: str = Field(min_length=1, description="Was die Tests abdecken")


def _norm(text: str) -> str:
    """Für den Zitatvergleich: nur Buchstaben und Ziffern zählen; Satzzeichen, Markdown und Zeilenumbrüche nicht.

    Im ersten Lauf mit Modell scheiterte der Testautor an einem weggelassenen Komma.
    """
    return " ".join(re.sub(r"[^\w]+", " ", text.replace("\\n", " ")).split()).lower()


class SpecCorpus:
    """Der Text der Aufgabe und ihrer Dateien; dagegen werden Zitate geprüft."""

    def __init__(self, task: Task):
        docs = []
        for source in task.files.values():
            try:
                docs.append(Path(source).read_text(encoding="utf-8"))
            except (UnicodeDecodeError, OSError):
                continue
        self.norm = _norm(task.prompt + "\n" + "\n".join(docs))

    def quoted(self, quote: str) -> bool:
        """Jedes Stück des Zitats (getrennt an ... oder …) steht im Text, zusammen mindestens acht Zeichen."""
        pieces = [p for p in (_norm(x) for x in re.split(r"\.\.\.|…", quote)) if p]
        return bool(pieces) and sum(map(len, pieces)) >= 8 and all(p in self.norm for p in pieces)


SPEC_LINE = re.compile(r"#\s*SPEC:\s*(.+)")


def find_tests(source: str) -> dict[str, tuple[int, int]]:
    """Testfunktionen (auch in Klassen) mit erster und letzter Zeile, 1-basiert, Dekoratoren eingeschlossen."""
    out = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            out[node.name] = (first, node.end_lineno or node.lineno)
    return out


def check_acceptance(source: str, corpus: SpecCorpus) -> tuple[int, str]:
    """Anzahl Tests und Fehlertext (leer, wenn alles stimmt)."""
    try:
        funcs = find_tests(source)
    except SyntaxError as exc:
        return 0, f"{ACCEPTANCE} kompiliert nicht: {exc}"
    if len(funcs) < 3:
        return len(funcs), f"{ACCEPTANCE} enthält {len(funcs)} Tests, verlangt sind mindestens drei."
    lines, problems = source.splitlines(), []
    for name, (first, last) in funcs.items():
        quotes = [mt.group(1) for ln in lines[max(0, first - 4):last] if (mt := SPEC_LINE.search(ln))]
        if not quotes:
            problems.append(f"{name}: keine Zeile `# SPEC: \"...\"`")
        problems += [f"{name}: Zitat nicht in der Aufgabe gefunden: {q.strip()[:120]}" for q in quotes
                     if not corpus.quoted(q)]
    return len(funcs), "\n".join(problems)


def red_tests(output: str) -> list[str]:
    return [f.split("::")[-1] for f in re.findall(r"^(?:FAILED|ERROR) (\S+?)(?: - |$)", output, re.M)]


def first_unquoted_operator(command: str) -> str | None:
    """Erster Shell-Operator, den /bin/sh als Operator ausführen würde; Text in Anführungszeichen zählt nicht.

    ; | & < > und Zeilenumbruch gelten nur außerhalb von Anführungszeichen. $( und ` ersetzt sh auch innerhalb
    doppelter Anführungszeichen, sie sind also nur in einfachen Anführungszeichen harmlos.
    """
    quote = ""  # "", "'" oder '"'
    i = 0
    while i < len(command):
        c = command[i]
        if quote == "'":
            if c == "'":
                quote = ""
        elif c == "\\":
            i += 1  # das nächste Zeichen ist maskiert
        elif c == "`" or command.startswith("$(", i):
            return "`" if c == "`" else "$("
        elif quote == '"':
            if c == '"':
                quote = ""
        elif c in "'\"":
            quote = c
        elif c in ";|&<>\n":
            return "\\n" if c == "\n" else c
        i += 1
    return None


MAX_COMMAND_SECONDS = 120  # wie RunCommandArgs.timeout_sec (le=120) im eigenen Loop


class QuotedShellToolset(ShellToolset):
    """ShellToolset mit den Regeln des eigenen Loops.

    - Operatoren in Anführungszeichen sind erlaubt. Die Bibliothek sucht sie als Teilstring im ganzen Befehl, dann
      scheitert schon `python -c "import a; print(a)"`.
    - Ein Befehl läuft höchstens MAX_COMMAND_SECONDS. Die Bibliothek nimmt jedes `timeout_seconds` des Modells an;
      ein Lauf hing so an einer Schleife über eine Milliarde Zahlen.
    Hängt an der privaten Methode _first_denied_operator; nach einem Update von pydantic-ai-harness prüfen.
    """

    def _first_denied_operator(self, command: str) -> str | None:
        return first_unquoted_operator(command) if self._denied_operators else None

    # ctx muss als RunContext annotiert sein: nur daran erkennt pydantic-ai, dass es den Kontext übergeben soll.
    # Mit `ctx: Any` wurde ctx zu einem Tool-Parameter des Modells, und der erste Aufruf brach ab (pai auf Splash, 13:18).
    async def run_command(self, ctx: RunContext[Any], command: str, *, timeout_seconds: float | None = None) -> str:
        timeout = self._default_timeout if timeout_seconds is None else timeout_seconds
        return await super().run_command(ctx, command, timeout_seconds=min(timeout, MAX_COMMAND_SECONDS))

    run_command.__doc__ = ShellToolset.run_command.__doc__  # daraus entsteht die Tool-Beschreibung


class QuotedShell(Shell):
    def _make_toolset(self) -> ShellToolset:
        # Direkt als Unterklasse bauen: ShellToolset registriert run_command schon im Konstruktor als gebundene Methode.
        return QuotedShellToolset(
            allowed_commands=self.allowed_commands, denied_commands=self.denied_commands,
            denied_operators=self.denied_operators, default_timeout=self.default_timeout,
            max_output_chars=self.max_output_chars, max_file_bytes=self.max_file_bytes,
            max_log_bytes=self.max_log_bytes, persist_cwd=self.persist_cwd,  # ohne persist_cwd gibt for_run self zurück
            allow_interactive=self.allow_interactive, env=self.env, denied_env_patterns=self.denied_env_patterns,
            secret_env=self.secret_env, tools=self.tools, id=self.id or "shell")


class ConfinedBackend(LocalWorkspaceBackend):
    """Startet jeden Befehl unter sandbox-exec, begrenzt auf den Laufordner (siehe harness.confine)."""

    def __init__(self, working_dir: str | Path, *, env: Any = None):
        super().__init__(working_dir, env=env)
        self.sandbox_root = Path(working_dir).resolve()  # Grenze bleibt der Laufordner, auch wenn das Modell cd macht

    async def _spawn(self, command: Any, working_dir: Path, env: Any) -> Any:
        argv = ["/bin/sh", "-c", command] if isinstance(command, str) else list(command)
        return await super()._spawn(confine(argv, self.sandbox_root), working_dir, env)


class ConfinedWorkspace(LocalWorkspace):
    def _backend(self) -> LocalWorkspaceBackend:
        return ConfinedBackend(self.working_dir, env=self.env)


def capabilities(variant: str, workdir: Path, limits: Limits, task: Task) -> list:
    workspace = ConfinedWorkspace(workdir, env={"PATH": f"{Path(sys.executable).parent}:{os.environ.get('PATH', '')}",
                                             "PYTHONDONTWRITEBYTECODE": "1"})
    extra = CODER_EXTRA if task.suite == "legacy" else (
        (CODER_EXTRA_FREE if task.free else CODER_EXTRA_HARD) + (TOOLS_HINT.format(use=USE_TOOL) if task.tools else ""))
    if variant == "coder":
        return [workspace, Coder(instructions=extra, repo_context=False)]
    if variant == "coder-rein":  # Vergleich mit fertigen Werkzeugen: Coder ab Werk, ohne Zusatz und ohne Abgabe-Prüfung
        return [workspace, Coder(repo_context=False)]
    if variant in ("coder-tuned", "coder-verify", "verify-author"):
        checkpoints = [SubmitCheckpoints()] if variant == "coder-verify" else []
        if variant == "coder-verify":
            extra += VERIFY_RULES
        if variant == "verify-author":
            extra = AUTHOR_INSTRUCTIONS
        return [
            workspace,
            # Coder kürzt alte Tool-Ergebnisse erst bei 70 % des Kontextfensters. Das Fenster von Qwen4 kennt die
            # Bibliothek nicht und nimmt 200.000 an; unsere Anfragen bleiben unter 35.000, es wurde also nie gekürzt.
            ClearToolResults(max_tokens=20_000, keep_pairs=limits.keep_full_outputs),
            # Schritte und Tokens, die noch übrig sind, bei jeder Anfrage; Coder meldet sich erst bei der letzten.
            ReportRemainingBudget(),
            *checkpoints,
            # coder-tuned: Coder schaltet die Erkennung gleicher Aufrufe ab, und gleiche Ergebnisse erkennt sie bei
            # der Shell nicht, weil jede Ausgabe eine neue Prozess-ID trägt: In shop_totals-1 lief derselbe Aufruf
            # 26-mal. coder-verify urteilt gar nicht über Schleifen (wie qwen-code seit 2026-11, siehe README);
            # Schritte, Tokens und Zeit begrenzen den Lauf.
            Coder(instructions=extra, repo_context=False,
                  detect_loops=False if variant == "coder-verify" else DetectLoops(repeated_call_threshold=3)),
        ]
    if variant == "coder-robust":
        return [
            workspace,
            ClearToolResults(max_tokens=20_000, keep_pairs=limits.keep_full_outputs),
            ReportRemainingBudget(),
            robust_reminders(),
            Coder(instructions=extra + CODER_ROBUST, repo_context=False,
                  detect_loops=DetectLoops(repeated_call_threshold=3)),
        ]
    if variant == "coder-opt":
        return [
            workspace,
            # Shell-Ausgaben auf 4000 Zeichen (Anfang und Ende) statt Coders 64000: pytest-Ausgaben sind der größte
            # wiederkehrende Posten im Verlauf, und jede Anfrage schickt den Verlauf neu mit.
            # bands=[]: sonst lagert die Voreinstellung jede Ausgabe über 10.000 Zeichen in eine Datei aus,
            # und das Modell liest legacy_harness.py (11.901 Zeichen) ein zweites Mal.
            ToolOutputLimits(id="short_shell_output", bands=[], per_tool={
                "shell": [Band(over=limits.output_chars, action=Truncate(max_chars=limits.output_chars))]}),
            Coder(instructions=extra, repo_context=False,
                  autonomy="max",        # niemand antwortet auf Rückfragen
                  sub_agents=False,      # kein delegate_task: ein Tool-Schema und ein Anleitungsblock weniger je Anfrage
                  max_image_side=None,   # keine Bilder in dieser Aufgabe
                  caching=False),        # die `cache`-Einstellung gilt Cloud-Anbietern, lokal ohne Wirkung
        ]
    return [
        workspace,
        FileSystem(tools=["read_file", "write_file", "edit_file", "list_directory", "search_files"],
                   read_only_patterns=(["test_*.py", "conftest.py"] if task.suite == "legacy" else sorted(task.protected))
                   + [PYTEST_INI[0]],
                   content_hashes=False),
        # python3 wie im eigenen Loop, der es auf python umschreibt
        QuotedShell(allowed_commands=task.commands + ["python3"] * ("python" in task.commands), denied_commands=[],
              denied_operators=[";", "|", "&", ">", "<", "$(", "`"], default_timeout=60,
              max_output_chars=limits.output_chars, tools=["run_command"]),
        ClearToolResults(max_tokens=20_000, keep_pairs=limits.keep_full_outputs),
        RepairToolArguments(),
        DetectLoops(),
    ]


def endpoint_key(ep: dict[str, Any]) -> str:
    """Schlüssel aus der Umgebung, sonst einmal per Befehl (az) holen; er bleibt nur im Speicher."""
    if ep.get("vendor") == "anthropic" and not ep["url"]:
        raise SystemExit("AZURE_ANTHROPIC_URL fehlt (https://<konto>.services.ai.azure.com/anthropic).")
    if not ep["key"] and ep.get("key_cmd"):
        ep["key"] = subprocess.run(ep["key_cmd"], capture_output=True, text=True, check=True, timeout=60).stdout.strip()
    return ep["key"] or "none"


class TokenPacer:
    """Hält die Tokens pro gleitender Minute unter einer Grenze, bevor eine Anfrage rausgeht.

    Azure Foundry begrenzt die Haiku-Bereitstellung auf 300.000 Tokens und 300 Anfragen pro Minute. Geschätzt wird die
    nächste Anfrage mit der Größe der vorigen (der Verlauf wächst nur). Die Wartezeit zählt zum Zeitbudget des Laufs.
    """

    def __init__(self, per_minute: int):
        self.per_minute, self.window, self.last, self.waited = per_minute, deque(), 0, 0.0

    async def wait(self) -> None:
        while True:
            now = time.monotonic()
            while self.window and now - self.window[0][0] > 60:
                self.window.popleft()
            if sum(n for _, n in self.window) + self.last <= self.per_minute or not self.window:
                return
            pause = 60 - (now - self.window[0][0]) + 0.5
            self.waited += pause
            await asyncio.sleep(pause)

    def add(self, tokens: int) -> None:
        self.window.append((time.monotonic(), tokens))
        self.last = tokens


PACER = TokenPacer(200_000)  # make_model setzt zwei Drittel der Grenze des Endpunkts, Rest für Schätzfehler
RATE_LIMITED = {"count": 0}  # Antworten mit HTTP 429; das SDK wiederholt sie selbst (Retry-After)


class PacedAnthropicModel(AnthropicModel):
    async def request(self, messages: Any, model_settings: Any, model_request_parameters: Any) -> ModelResponse:
        await PACER.wait()
        response = await super().request(messages, model_settings, model_request_parameters)
        PACER.add((response.usage.input_tokens or 0) + (response.usage.output_tokens or 0))
        return response


async def _count_429(response: Any) -> None:
    if response.status_code == 429:
        RATE_LIMITED["count"] += 1


def make_model(ep: dict[str, Any]) -> Any:
    if ep.get("vendor") == "anthropic":  # Azure Foundry: {url}/v1/messages mit x-api-key
        import anthropic
        import httpx2
        client = anthropic.AsyncAnthropic(
            api_key=endpoint_key(ep), base_url=ep["url"], max_retries=8,  # 429 und 5xx mit Retry-After wiederholen
            http_client=httpx2.AsyncClient(timeout=300, event_hooks={"response": [_count_429]}))
        PACER.per_minute = ep.get("tokens_per_minute", 300_000) * 2 // 3  # ein Endpunkt je Prozess
        return PacedAnthropicModel(ep["model"], provider=AnthropicProvider(anthropic_client=client))
    return OpenAIChatModel(ep["model"], provider=OpenAIProvider(base_url=f"{ep['url']}/v1", api_key=endpoint_key(ep)))


def run_task(task: Task, endpoint: str, workdir: Path, limits: Limits, variant: str = "pai") -> RunMetrics:
    ep = ENDPOINTS[endpoint]
    m = RunMetrics(harness=variant, task=task.name, endpoint=endpoint, model=ep["model"], confined=CONFINED)
    model = make_model(ep)
    settings = {"temperature": 0.2, "max_tokens": limits.max_output_tokens, "extra_body": ep["extra"]}
    if os.environ.get("CODER_OHNE_TEMPERATUR"):  # Vergleich mit fertigen Werkzeugen, die keine Temperatur schicken
        del settings["temperature"]
    start = time.perf_counter()
    limited0, paced0 = RATE_LIMITED["count"], PACER.waited
    helpers: dict[str, list] = {}  # Verlauf des Testautors, am Ende neben transcript.json
    corpus = SpecCorpus(task) if variant == "coder-verify" else None

    def count_helper(name: str, msgs: list) -> None:
        helpers[name] = msgs
        for msg in msgs:
            if isinstance(msg, ModelResponse):
                m.helper_steps += 1
                m.prompt_tokens += msg.usage.input_tokens or 0
                m.completion_tokens += msg.usage.output_tokens or 0

    if variant == "coder-verify":
        task = write_acceptance(task, workdir, limits, model, settings, corpus, m, count_helper)
    box = prepare(task, workdir, limits)
    if task.free and task.tools:  # mitgelieferte Tools sind von Anfang an freigeschaltet
        for tool in sorted((workdir / "tools").glob("*.py")):
            box.register_tool(RegisterToolArgs(name=tool.stem))
    instructions = None
    if variant == "pai":
        instructions = INSTRUCTIONS if task.suite == "legacy" else system_prompt(task, USE_TOOL)

    agent = Agent(
        model, output_type=str if variant == "coder-rein" else FinishArgs, instructions=instructions,
        retries=10, model_settings=settings, capabilities=capabilities(variant, workdir, limits, task),
    )

    hint = {"given": False}  # rote Abnahmetests werden einmal gemeldet, danach entscheiden die Tests der Aufgabe
    end_red = {"hit": False}  # am Ende des Budgets mit roten Abnahmetests abgegeben

    def at_end(ctx: RunContext[Any]) -> bool:
        """Letzter Schritt oder letzte Minute: Hier erzwingt Coder die Abgabe, sie ist keine bewusste."""
        last = bool(ctx.usage_limits and ctx.usage_limits.request_limit
                    and ctx.usage.requests >= ctx.usage_limits.request_limit)
        return last or time.perf_counter() - start > limits.max_seconds - 60

    async def verify(ctx: RunContext[Any], report: FinishArgs) -> FinishArgs:
        # coder-verify: Abnahme nur über die Tests der Aufgabe; Abnahmetests und eigene Tests sind ein Hinweis.
        output, green = box.check(task_tests_only=variant == "coder-verify", skip=(ACCEPTANCE,))
        if not green:
            m.failed_checks += 1
            raise ModelRetry(f"CHECK ROT: nicht angenommen. Ausgabe des Harness-Checks:\n{output}")
        if variant == "coder-verify" and m.acceptance_tests:
            out, ok = box._run(CHECK + [ACCEPTANCE], 120)
            m.acceptance_red_at_delivery = [] if ok else red_tests(out)
            if not ok and not hint["given"]:
                hint["given"] = True
                m.acceptance_hints += 1
                raise ModelRetry(ACCEPTANCE_HINT + out)
            if not ok and at_end(ctx):
                # Die zweite Abgabe mit roten Abnahmetests soll ein bewusster Widerspruch sein. Am Ende des Budgets
                # ist sie erzwungen: In hard-blind-coder-verify-oq6-splash logstats-1 lief so ein Modul durch, an
                # dem 8 richtige Abnahmetests rot waren. Nicht annehmen; der Lauf endet ohne Abgabe.
                end_red["hit"] = True
                raise ModelRetry("Nicht angenommen: Abnahmetests sind am Ende des Budgets noch rot.")
        return report

    if variant != "coder-rein":  # coder-rein endet wie opencode und Claude Code, wann das Modell will
        agent.output_validator(verify)

    if task.tools:  # selbst gebaute Tools: hier über zwei feste Tools, der eigene Loop hängt sie direkt an die Tool-Liste
        @agent.tool_plain
        def register_tool(name: str) -> str:
            """Prüft tools/<name>.py und schaltet es als eigenes Tool frei."""
            try:
                return box.register_tool(RegisterToolArgs(name=name))
            except (ToolError, ValidationError) as exc:
                raise ModelRetry(str(exc)) from exc

        @agent.tool_plain
        def use_tool(name: str, args: dict[str, Any]) -> str:
            """Ruft ein mit register_tool freigeschaltetes eigenes Tool auf. args: die Argumente des Tools."""
            if name not in box.custom:
                raise ModelRetry(f"Tool '{name}' ist nicht registriert. Registriert: {', '.join(box.custom) or 'keines'}")
            m.custom_tool_calls += 1
            return box.call_tool(name, json.dumps(args))[0]

    if task.browser_tool:
        @agent.tool_plain(description=BROWSER_CHECK)
        def browser_check(page: str = "index.html", width: int = 1280, height: int = 800, select: list[str] = []) -> str:
            try:
                return box.browser_check(BrowserCheckArgs(page=page, width=width, height=height, select=select))
            except (ToolError, ValidationError) as exc:
                raise ModelRetry(str(exc)) from exc

    with capture_run_messages() as messages:
        try:
            # Der Testautor hat eigene Grenzen (AUTHOR_STEPS); der Entwickler behält das volle Budget der
            # Aufgabe. Im ersten Lauf nahm der Testautor ihm sonst Tokens weg, und er endete am Token-Budget.
            result = agent.run_sync(task.prompt, timeout=limits.max_seconds, usage_limits=UsageLimits(
                request_limit=limits.max_steps, total_tokens_limit=limits.max_total_tokens))
            report = result.output if isinstance(result.output, FinishArgs) else FinishArgs(
                root_cause="(coder-rein: freie Schlussantwort)", summary=str(result.output).strip() or "-")
            m.solved, m.report, m.stop_reason = True, report, "solved"
        except UsageLimitExceeded as exc:
            m.stop_reason = "max_steps" if "request" in str(exc) else "token_budget"
        except RunTimedOut:
            m.stop_reason = "time_budget"
        except UnexpectedModelBehavior as exc:
            m.stop_reason = f"retries_exhausted: {str(exc)[:120]}"
            m.truncated_replies += "token limit" in str(exc)  # pydantic-ai bricht bei abgeschnittener Antwort ab
        except ModelHTTPError as exc:  # z. B. oMLX 500 invalid_tool_call (#5972): pydantic-ai bricht den Lauf ab
            m.stop_reason = f"http_{exc.status_code}"
            m.lost_tool_calls += exc.status_code == 500
    if end_red["hit"] and not m.solved:
        m.stop_reason = f"acceptance_red_at_end ({m.stop_reason})"
    m.latency_sec = round(time.perf_counter() - start, 2)
    m.rate_limited, m.paced_sec = RATE_LIMITED["count"] - limited0, round(PACER.waited - paced0, 1)

    retry_prompts = 0
    for msg in messages:
        if isinstance(msg, ModelResponse):
            m.steps += 1
            m.prompt_tokens += msg.usage.input_tokens or 0
            m.completion_tokens += msg.usage.output_tokens or 0
            calls = [p for p in msg.parts if isinstance(p, ToolCallPart)]
            m.tool_calls += len(calls)
            if not calls:
                text = "".join(p.content for p in msg.parts if isinstance(p, TextPart))
                if any(tag in text for tag in MARKUP):
                    m.lost_tool_calls += 1
                else:
                    m.text_replies += 1
        elif isinstance(msg, ModelRequest):
            for part in msg.parts:
                if isinstance(part, RetryPromptPart):
                    retry_prompts += 1
                elif isinstance(part, ToolReturnPart) and part.tool_name in ("run_command", "shell") \
                        and "[exit code:" in str(part.content):
                    m.failed_commands += 1
    # Jeder Fehler kommt bei pydantic-ai als RetryPromptPart zurück: rote Checks und Textantworten abziehen
    m.tool_errors = max(0, retry_prompts - m.failed_checks - m.text_replies - m.lost_tool_calls)
    m.retries = m.tool_errors + m.failed_checks + m.lost_tool_calls + m.text_replies + m.truncated_replies
    m.first_pass = m.solved and m.failed_checks == 0
    m.tool_calls_until_solved = m.tool_calls if m.solved else None
    (workdir / "transcript.json").write_bytes(ModelMessagesTypeAdapter.dump_json(messages, indent=1))
    for name, msgs in helpers.items():
        (workdir / f"transcript-{name}.json").write_bytes(ModelMessagesTypeAdapter.dump_json(msgs, indent=1))
    return m


def write_acceptance(task: Task, workdir: Path, limits: Limits, model: Any, settings: dict, corpus: SpecCorpus,
                     m: RunMetrics, count_helper: Any) -> Task:
    """Testautor in einem eigenen Ordner mit dem Startzustand; nur test_abnahme.py kommt in den Laufordner.

    Gibt die Aufgabe mit test_abnahme.py als geschützter Datei zurück, oder unverändert, wenn keine gültigen Tests
    entstanden (dann arbeitet der Entwickler wie coder-tuned).
    """
    side = workdir.parent / "_verify" / workdir.name
    shutil.rmtree(side, ignore_errors=True)
    author_dir = side / "autor"
    for rel, source in task.files.items():
        (author_dir / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, author_dir / rel)
    # Ohne pytest.ini sucht pytest oberhalb nach Konfiguration und scheitert an der Sandbox (PermissionError auf den
    # Benutzerordner); im ersten Lauf kostete das den Testautor sieben seiner fünfzehn Schritte.
    (author_dir / PYTEST_INI[0]).write_text(PYTEST_INI[1], encoding="utf-8")
    author = Agent(model, output_type=AuthorReport, retries=5, model_settings=settings,
                   capabilities=capabilities("verify-author", author_dir, limits, task))

    @author.output_validator
    def accept(report: AuthorReport) -> AuthorReport:
        path = author_dir / ACCEPTANCE
        if not path.is_file():
            raise ModelRetry(f"{ACCEPTANCE} fehlt im Arbeitsverzeichnis.")
        n, problems = check_acceptance(path.read_text(encoding="utf-8", errors="replace"), corpus)
        if problems:
            raise ModelRetry("Nicht angenommen, bitte korrigieren. Ein Zitat muss Wort für Wort in der Aufgabe oder ihren "
                             "Dateien stehen; kopiere es von dort, Auslassungen mit ... sind erlaubt:\n" + problems)
        return report

    with capture_run_messages() as msgs:
        try:
            author.run_sync(task.prompt, timeout=limits.max_seconds / 3, usage_limits=UsageLimits(
                request_limit=AUTHOR_STEPS, total_tokens_limit=limits.max_total_tokens // 4))
            ok = True
        except Exception as exc:  # Testautor gescheitert: ohne Abnahmetests weiter
            ok = False
            print(f"  Testautor ohne Ergebnis: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
    count_helper("autor", msgs)
    if not ok:
        return task
    stored = side / ACCEPTANCE
    shutil.copyfile(author_dir / ACCEPTANCE, stored)
    m.acceptance_tests = len(find_tests(stored.read_text(encoding="utf-8")))
    return task.model_copy(update={"protected": {**task.protected, ACCEPTANCE: stored}})
