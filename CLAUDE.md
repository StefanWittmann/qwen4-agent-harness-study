# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

An agent harness that tests Qwen4 on a real repair job. It compares two harnesses (an own tool loop and pydantic-ai-harness) on two inference servers running the same weights: oMLX (port 11434) and Splash (port 8000, `splash-m1` with a prepared model folder in `SPLASH_MODEL_DIR`). It is a git repository with a single commit; private values (paths, Azure names) live only in the local, ignored `.env`.

`docs/STUDIE.md` (German) is the full write-up with results and open points; `README.md` (English) is the short public overview with the key table. Keep both in step when results or variants change. `runs/` and `handoffs/` are not committed; `examples/` holds four transcripts with personal paths replaced (`<repo>`, `~`). The repo is public on GitHub as `qwen4-agent-harness-study` with a single commit: never commit secrets, personal paths, account or resource names, or references to other local projects. License: MIT (`LICENSE`, holder StefanWittmann).

Decision (2026-12-08): the harness to use is `--harness coder` on Splash with the 4-bit model (11/12 in `--blind`, no silent wrong result, fastest). The other variants stay for comparison. Addendum (2026-12-09): the same `coder` with thinking on `low` (`SPLASH_REASONING=low`) solved 12/12 in `--blind` with 43 % fewer tokens (`results/hard-blind-coder-think-low-splash.jsonl`). With `--task`, `run` appends to the result file and continues the run numbering instead of overwriting.

## Commands

```bash
uv sync                                              # Python >= 3.11, deps in pyproject.toml
uv run harness.py run --endpoint omlx --repeat 3     # all tasks, writes results/omlx.jsonl
uv run harness.py run --endpoint omlx --task exit_codes   # one task (name = tasks/test_<name>.py)
uv run harness.py splash-serve                       # start splash-m1 in the foreground (own terminal)
uv run harness.py run --endpoint splash --repeat 3
uv run harness.py compare results/omlx.jsonl results/splash.jsonl
uv run harness.py run --endpoint omlx --harness pai --repeat 3   # same tasks through pydantic-ai-harness, writes results/pai-omlx.jsonl
uv run harness.py run --endpoint omlx --harness coder-opt        # also: coder, coder-tuned, coder-robust, coder-verify
uv run harness.py run --suite hard --endpoint splash --harness coder-verify --blind   # realistic mode, writes results/hard-blind-coder-verify-splash.jsonl
uv run harness.py run --suite hard --endpoint omlx --repeat 3    # task set hard, writes results/hard-omlx.jsonl (hard-pai-omlx.jsonl etc.)
uv run harness.py selftest                           # hard tasks without a model: start red, reference solution green
python costs.py hard-blind-coder-azure-haiku haiku   # tokens (uncached, cache write/read, output) and USD per run from transcripts
```

There are two task sets (`--suite`, default `legacy`). `legacy` is the three repairs of `harness.txt`; `hard` is the four task folders under `tasks/`. `--task <name>` selects tasks from either set by name. Every hard result file gets the prefix `hard-`.

`web_search_tool` needs `TAVILY_API_KEY` (export it or put it in `.env`). The harness removes the key from its own environment and passes it only to the process of a tool the model built; `selftest` skips the live part without it.

`--endpoint azure-haiku` runs Claude Haiku 5.5 on Azure Foundry (an Anthropic deployment `claude-haiku-5-5`; `AZURE_ANTHROPIC_URL`, `AZURE_RESOURCE_GROUP` and `AZURE_AI_ACCOUNT` come from `.env`) through `AnthropicModel`; only the pydantic-ai harnesses support it, the own loop refuses. The key comes from `AZURE_ANTHROPIC_KEY` or is fetched once per process with `az` and kept only in memory. Haiku ignores `temperature`. The deployment allows 300,000 tokens and 300 requests per minute: `PacedAnthropicModel` waits before a request while the tokens of the last minute plus the previous request exceed 200,000 (`TokenPacer`), and the Anthropic client retries 429/5xx up to 8 times with Retry-After; `rate_limited` and `paced_sec` record it. It costs money per token: ask before running it.

To test another model, set `LLM_MODEL` or `SPLASH_MODEL` and pass `--label` so the result file does not overwrite an existing one. `mlx-community/Qwen4-35B-A3B-4bit` is available and untested. `mlx-community/Qwen4-35B-A3B-oQ6e-mtp` was tested on Splash (`results/hard-*oq6-splash.jsonl`, own shim folder in `SPLASH_MODEL_DIR` plus `SPLASH_MODEL`); it needs oMLX's Qwen4 unloaded, as both do not fit in 64 GB.

oMLX needs `LLM_API_KEY`. `harness.py` calls `load_dotenv()`, so put it in a local `.env` or export it. `LLM_URL`, `LLM_MODEL`, `SPLASH_URL`, `SPLASH_MODEL`, `SPLASH_MODEL_DIR` (model folder for `splash-serve`, required) and `SPLASH_API_KEY` override the defaults. `SPLASH_REASONING` (default `none`; `low`, `medium`, `high`) sets Splash's `reasoning_effort`.

The files in `tasks/` are not a test suite for this repo. The legacy tests fail by design against `harness.txt`, and each hard task's `repo/` holds deliberate bugs; do not run them from the repo root and do not "fix" them.

## Architecture

- `harness.txt` is the old harness draft (Python source). It is the repair target and must stay unchanged: each task's red tests depend on its bugs.
- `tasks/test_<name>.py` defines one task each; `tasks/conftest.py` stubs `openai` and plays scripted tool calls into the old harness.
- `tasks/<name>/` defines one hard task each: `task.toml` (prompt, `protected` files, allowed `commands`, optional `tools`, `env`, `grounding`, and `[limits]`), `repo/` (start state), `hidden/` (tests only the check sees) and `solution/` (reference fix, used only by `selftest`). The four tasks: `config_report` (bugs only described in `BUGREPORT.md`, visible tests green), `logstats` (new module from `SPEC.md`, no code and no visible tests), `shop_totals` (three causes across two modules), `web_search_tool` (the model writes, registers and uses its own Tavily search tool).
- `harness.py` is the whole harness. For each run it creates `runs/<label>/<task>-<n>/`, copies the task's start state there (legacy: `harness.txt` as `legacy_harness.py` with `conftest.py` and one test file), and lets the model work on it. `transcript.json` in that folder holds the full message history. `load_tasks()` builds both sets as `Task` objects.

- `pai_harness.py` runs the same tasks through pydantic-ai-harness (`--harness pai`). It imports the sandbox setup, check, schemas and metrics from `harness.py`, composes FileSystem and Shell with the same limits, and enforces the check in an `output_validator`. Its `tool_errors` are derived from `RetryPromptPart` counts; `blind_repeats` and `llm_sec` are not measured there. `--harness coder` uses `Coder()` as shipped, `--harness coder-opt` a trimmed `Coder`, and `--harness coder-tuned` `Coder()` plus `ClearToolResults(max_tokens=20_000)` (Coder's own clears at 70 % of a context window it assumes to be 200,000 for Qwen4, so it never fired), `ReportRemainingBudget()` and `DetectLoops(repeated_call_threshold=3)` (Coder turns that check off); `--harness coder-robust` is `coder-tuned` plus two working rules in the instructions (`CODER_ROBUST`) and `robust_reminders()` (`SystemReminders`: submit reminder from 40 % of steps, test-edit reminder); `--harness coder-verify` is the `coder-tuned` stack plus an independent test author (writes `test_abnahme.py` from the task in a copy of the start state under `runs/<label>/_verify/`; every test needs a `# SPEC: "..."` quote that the harness checks against the task text, ignoring punctuation and markdown), `SubmitCheckpoints` (a `WrapUpAtLimits` subclass with its own id that forces a submission at 50 % of the steps), and a gate on the task's own tests only (`check(task_tests_only=True, skip=(ACCEPTANCE,))`); red acceptance tests are reported once as a hint, the next submission is accepted if the task tests are green (`acceptance_hints`, `acceptance_red_at_delivery`), except at the last step or last minute, where Coder forces the submission (`stop_reason` `acceptance_red_at_end (...)`); `coder-verify` runs `Coder(detect_loops=False)`. An earlier, much larger version (arbiters, review with evidence, rollback) was replaced by this one; its history is in the README. All of them accept any shell command and have no write protection for tests, so their numbers are not a like-for-like comparison. Keep `repo_context=False` on them: otherwise Coder loads this file, which names the bugs. The `pai` variant uses `QuotedShell`, a subclass that overrides the private `ShellToolset._first_denied_operator`: the library rejects a denied operator anywhere in the command string, even inside quotes, which blocked every `python -c "a; b"` (114 rejections, 2 of 12 solved in the first hard `pai` run, kept as `results/hard-pai-v1-omlx.jsonl`). `first_unquoted_operator` follows `/bin/sh` quoting instead (the library runs commands through a shell; the own loop does not). `pai` also allows `python3` when `python` is allowed, as the own loop rewrites it. `QuotedShellToolset.run_command` also clamps the model's `timeout_seconds` to `MAX_COMMAND_SECONDS` (120, like the own loop's `run_command`): the library accepts any value, and a hung `python3 -c` loop once held a run until its 900 s budget while oMLX unloaded the idle model. `results/hard-pai-omlx.jsonl` predates the clamp; the Splash runs have it. The override must annotate `ctx: RunContext[Any]` (with `RunContext` imported at module level, as the file uses `from __future__ import annotations`): pydantic-ai passes the run context only when it recognises that annotation, and with `ctx: Any` the first pai run on Splash crashed on its first command. Recheck the override after updating pydantic-ai-harness. Keep `bands=[]` on the `ToolOutputLimits` of `coder-opt`: its default spills every tool output over 10,000 characters to a file, which made the model read `legacy_harness.py` twice (`results/coder-opt-v1-*.jsonl` are those discarded runs).
- **Command sandbox**: every command of every harness runs under `sandbox-exec` (`harness.confine`, profile from `sandbox_profile`): inside the home folder only the run folder is readable and writable, plus read access to the Python installation and `.venv`; network stays open. The own loop wraps `_run` (commands and check) and `_tool`; `pai_harness.ConfinedWorkspace`/`ConfinedBackend` wrap every shell command of `pai` and the Coder variants. Reason: in `runs/hard-pai-splash/web_search_tool-3` the model read the hidden test and reference solution via `python3 -c`. pytest walks up looking for config and failed on the blocked repo `pyproject.toml`, so the check writes a write-protected `pytest.ini` into the run folder. `RunMetrics.confined` records it; results before `hard-coder-tuned-splash` ran without the sandbox. If you add a command path that spawns a process, wrap it with `confine`.
- Model runs load the local GPU and distort each other's timings. Do not start a run (or `splash-serve`) without asking; another test may be in progress.

### Rules the loop enforces (own loop)

- **Finishing**: the model must call the `finish` tool. The harness then copies the original test files back over the sandbox and runs pytest itself; only a green result ends the run. A red result goes back to the model as the tool result. In hard tasks the check also lays the `hidden/` tests into the sandbox for the run and removes them afterwards; with `grounding`, it additionally requires a successful call of the model's own tool and an answer file that names a URL from that tool's output.
- **Own tools** (hard tasks with `tools = true`): the model writes `tools/<name>.py` (`class Args(BaseModel)`, `def run(args) -> str`, `DESCRIPTION`), calls `register_tool`, and from then on the tool appears in the tool list (in `pai`/`coder` it is called through `use_tool`). Each call runs in a separate process that alone gets the task's `env` keys; outputs are redacted.
- **Connection**: plain `requests.post` to `{url}/v1/chat/completions` with a Bearer key. Thinking is off on both servers, by different request fields (`ENDPOINTS[...]["extra"]`).
- **Sandbox**: paths must resolve inside the run folder, test files and `pytest.ini` are write-protected, `run_command` runs without a shell and only allows pytest, ruff, ls and grep (hard tasks: the task's `commands`, which add `python`), with a scrubbed environment and a timeout.
- **Self-correction**: a call identical to one that already failed is not executed again until a file changes; the model gets the earlier error back and the run counts a `blind_repeats`.
- **Limits**: `Limits` holds max steps, total token budget, time budget, and how many recent tool outputs stay unshortened. Defaults 25 steps, 300,000 tokens, 600 s; the hard tasks set 40 steps, 600,000 tokens, 900 s in `task.toml`; `--max-steps`, `--max-tokens`, `--max-seconds` override both. Shortly before a limit the loop tells the model once to finish.
- **Output limit**: `Limits.max_output_tokens` (16,384) is sent as `max_tokens` by every harness. Generating code must never hit it (user requirement; at 4096 whole modules were cut off). A reply with `finish_reason == "length"` counts as `truncated_replies`; the own loop does not execute its partial tool calls and asks the model to split large content, pydantic-ai ends the run.
- **Lost tool calls**: a reply with tool markup in `content` or an HTTP 500 counts as `lost_tool_calls` (oMLX issue #5972) and the model is asked to resend.

### Metrics

`--blind` (any harness) is the realistic mode: `Task.blind` makes `Sandbox.check()` skip the hidden tests, so the gate is visible plus model-written tests; afterwards `score_blind()` runs only the task's test files (protected and hidden, by path) without feedback and writes `bewertung.txt`. Then `solved` = `delivered` and `hidden_green`, and `silent_wrong` marks accepted but wrong results. In the default mode the check still runs every test in the folder, including the model's own, and returns hidden test output to the model; results before `--blind` were measured that way.

`RunMetrics` is written as one JSON line per run. `first_pass` means solved with the first `finish` check green. `retries` is the sum of `tool_errors`, `failed_checks`, `lost_tool_calls`, `text_replies` and `truncated_replies`. A red pytest run through `run_command` counts as `failed_commands`, not as a retry.

Adding a tool takes an `*Args` model, a `Sandbox` method of the same name, and an entry in `TOOL_ARGS`.

## Conventions

Comments, prompts, tool descriptions and error strings are in German. Keep model-facing text in German.
