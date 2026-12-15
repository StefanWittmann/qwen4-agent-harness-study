# Qwen4 Agent Harness Study

**How far does a local 35B model get as a coding agent, and how much harness do you really need?**

A two-day vibe-coding study (built with Claude Code), December 2026: Qwen4-35B-A3B runs locally on an Apple M1 Ultra and has to fix, extend and build Python code, with nothing but tools in a sandboxed folder. Several agent harnesses compete on the same tasks, from a hand-written tool loop to [pydantic-ai-harness](https://pydantic.dev/docs/ai/harness/) `Coder`, from plain to heavily "verified". A cloud check with Claude Haiku and Sonnet on Azure Foundry closes the loop.

> **Result in one sentence:** A plain `Coder` on 4-bit Qwen4 solves 11 of 12 tasks realistically measured. More harness logic did not close the gap. A better model did (Claude Haiku, 12 of 12 for 6.8 US cents), and so did switching on Qwen4's own thinking at the lowest level: 12 of 12, faster and with 43 % fewer tokens.

The full write-up with every run, failure analysis and dead end is in German: [`docs/STUDIE.md`](docs/STUDIE.md). Code comments and all model-facing prompts are German as well, because every result was measured with them.

---

## Key findings

1. **Keep it simple.** The shipped `Coder` from pydantic-ai-harness, without any additions, was as good as the best custom variant and the only one with no silently wrong result.
2. **Measure blind, or you fool yourself.** With feedback from hidden tests, `Coder` on 6-bit Qwen4 looked like 12/12. Measured realistically (hidden tests only after the run, no feedback), it is 9/12.
3. **Verification by the same model does not buy reliability.** Five attempts at a "verifying" harness (independent test author, arbiters, review with executable evidence, rollback) each failed in a new way, four of five times because of the verification layers themselves. The slim final version (`coder-verify`) is roughly on par with plain `Coder`, at twice the time.
4. **4-bit is enough.** The 6-bit quant was not measurably better (9-11/12 either way, within noise).
5. **The gap is model quality, not harness logic.** All Qwen4 failures were misreadings of a spec (`logstats`, `config_report`). Claude Haiku 5.5 with the same plain `Coder` solved all 12.
6. **A little thinking closes it.** With reasoning on `low` (`SPLASH_REASONING=low`), the same `Coder` on 4-bit Qwen4 solved 12/12 with no silently wrong result, in 50 s instead of 63 s and with 88k instead of 154k tokens per run: it takes fewer, better-aimed steps. `logstats` went from 2/3 to 3/3 (6/6 across two runs). Higher levels are not measured.
7. **Self-hosted is a trade-off.** Local works, but without professional hardware the most stable path is an API. This repo is a study of the limits; the next project will run on Qwen4 (Splash, 4-bit MTP).
8. **An agent has to see what it builds.** For a web page, tests in code miss what only a browser shows. With a browser check as a tool, Qwen4 solved 6 of 6 shader tasks; without it 3 of 6, the other three silently wrong ([addendum](#addendum-can-the-agent-see-its-own-page-browser-check)).

## Results (realistic "blind" mode, task set `hard`, 3 runs per task)

| Model | Where | Harness | Solved | Silently wrong | s/run | Tokens/run | Cost/run |
|---|---|---|---|---|---|---|---|
| Qwen4 35B-A3B **4-bit**, thinking `low` | Splash, M1 Ultra (local) | `coder` | **12/12** | 0 | 50 | 88k | electricity only (~0.05 ct, estimate) |
| Qwen4 35B-A3B **4-bit** | Splash, M1 Ultra (local) | `coder` | **11/12** | 0 | 63 | 154k | electricity only (~0.06 ct, estimate) |
| Qwen4 35B-A3B 4-bit | Splash, M1 Ultra (local) | `coder-verify` | 11/12 | 1 | 111 | 254k | electricity only |
| Qwen4 35B-A3B 6-bit | Splash, M1 Ultra (local) | `coder` | 9/12 | 1 | 57 | 172k | electricity only |
| Qwen4 35B-A3B 6-bit | Splash, M1 Ultra (local) | `coder-verify` | 11/12 | 1 | 142 | 219k | electricity only |
| Claude Haiku 5.5 | Azure Foundry | `coder` | **12/12** | 0 | 35 | 84k | 0.57 US ct |
| Claude Sonnet 5.5 | Azure Foundry | `coder` | 4/4 (one pass) | 0 | 95* | 72k | 8.4 US ct |

\* 55 s of that is client-side throttling to stay below Sonnet's 80k tokens/min limit.
Prompt caching (switched on by `Coder` for Anthropic) served over 80 % of the Claude input tokens; prices are list prices, see [`docs/STUDIE.md`](docs/STUDIE.md).
"Solved" = the harness accepted the result **and** all hidden tests pass. "Silently wrong" = accepted, but hidden tests fail: the worst outcome in practice.

## The setup

**Model.** `Qwen4-35B-A3B` (mixture of experts, 3B active), 4-bit `oQ4e-mtp` and 6-bit `oQ6e-mtp` builds with multi-token prediction, thinking off (except the thinking `low` run).

**Servers (same weights).**
- oMLX, the MLX server already in use.
- **Splash**, the exotic side dish: the official build needs an M3 or newer, so this study uses the unofficial community port `splash-m1` for M1/M2. It was faster than oMLX in every harness (e.g. `Coder` 53 s instead of 98 s per run).

**Harnesses.**

| Variant | What it is |
|---|---|
| `own` | hand-written tool loop (`harness.py`): pydantic v2 schemas, plain `requests`, no SDK |
| `pai` | pydantic-ai-harness building blocks (FileSystem, Shell) with the same limits |
| `coder` | pydantic-ai-harness `Coder()` as shipped: **the chosen one** |
| `coder-opt`, `coder-tuned`, `coder-robust` | trimmed / tuned / hardened `Coder` variants, kept for comparison |
| `coder-verify` | `Coder` plus an independent test author whose quotes the harness checks mechanically; red acceptance tests are a one-time hint, not a gate |

**Tasks (`hard` set, `tasks/<name>/`).**

| Task | What the model has to do |
|---|---|
| `config_report` | fix bugs that are only described in a bug report; the visible tests are already green |
| `logstats` | build a new module from a spec alone: no code, no tests. **The shaky one for Qwen4** |
| `shop_totals` | fix three causes across two modules |
| `web_search_tool` | write its own Tavily web search tool, register it, and answer a question with sources |

More task folders are used by the tool comparison (`werkzeug_rahmen.py`): `shader_fix`, `raumplan_bug`, `lager_umbau`, `landing_profi`, `tabelle_stunde`, and six tasks in other languages: `js_bug`, `js_feature` (JavaScript, `node --test`), `ps_bug`, `ps_feature` (PowerShell, Pester), `go_bug`, `go_feature` (Go, `go test`). Each has a bug or a feature with traps that a shallow solution misses; hidden tests decide.

There is also a smaller `legacy` set (three repairs of an old harness draft, `harness.txt`), which turned out too easy to separate the harnesses.

## Security: the agent only writes in its own folder

Every command the model runs, in every harness, goes through macOS `sandbox-exec` (`harness.confine`):

- Inside the home folder only the run folder is readable and writable; the Python installation and `.venv` are read-only.
- Test files are write-protected and reset before every check.
- API keys never enter the model's environment. The Tavily key only reaches the process of the tool the model built, and outputs are redacted.
- Per-command timeout (120 s) plus step, token and time budgets per run.

A probe through the same mechanism:

| Attempt | Result |
|---|---|
| write inside the run folder | allowed |
| write into the home folder | blocked |
| read `harness.py` / a hidden test | blocked |
| list `~/.ssh` | blocked |

Why it matters: before the sandbox existed, Qwen4 went looking for the missing API key in one run, found the task folder via absolute paths, and read the hidden tests and the reference solution through `python3 -c`. The file tools had refused, Python had not. Agents route around limits when they chase a goal.

Still open by design: network access (the search tool needs it) and reading outside the home folder. For real use, an agent belongs in a container or VM.

## Addendum: can the agent see its own page? (browser check)

A reader asked after the first write-up: is there a browser test in the sandbox, or only tests in code? Until then, only code. That is a real gap: a GLSL shader is just a string to Python and to any syntax check. If it does not compile, three.js throws nothing; it logs to the browser console and the canvas stays black. Their model had edited a shader bug six times without finding it.

So the sandbox got a browser. `browser_probe.py` (standard library only, about 200 lines) serves the page from a local web server, puts a measuring script in front of it and loads it in the installed Chrome, headless, inside the same `sandbox-exec` confinement as every other command.

```mermaid
flowchart TD
    M["Qwen4 in Coder"] -->|"reads and edits"| F
    M -->|"browser_check, only with --browser"| P
    A["Acceptance by the harness: hidden browser test"] --> P
    X["The model's own shell commands"] -.->|"starting a browser is blocked"| C

    subgraph S["sandbox-exec: only the run folder is readable and writable"]
        F["Run folder: index.html, css, js, three.js"]
        P["browser_probe.py"] --> W["Local web server plus measuring script"]
        W --> C["Headless Chrome"]
        C -->|"loads the page"| F
    end

    C -->|"console errors and warnings, canvas colours, movement after 1 s, covered elements"| R["JSON report"]
    R --> M
    R --> A
```

**What the report contains, and why each part is needed.**

| Measured | Catches |
|---|---|
| console errors and warnings, failed loads | a shader that does not compile, a deprecated three.js API |
| number of distinct colours on the canvas | a canvas that stays black or blank |
| share of pixels that changed after 1 s | a frozen animation: a uniform named differently in the shader and in JavaScript gives **no** error at all |
| which element lies on top at the centre of a selector | a canvas covering the headline or the button |
| page width at 390 px | horizontal scrolling on a phone |

**Two tasks.** `shader_fix` is a finished three.js landing page with three planted faults that only a browser shows (shader does not compile, uniform name mismatch, canvas covers the button); the visible code tests are green from the start. `shader_landing` has the model build such a page from a brief, using a prepared Tavily search tool to look up the current three.js documentation.

**Result** (`coder` on Splash, 4-bit Qwen4, thinking `low`, blind mode, 3 runs per task):

| | Without a browser | With `browser_check` |
|---|---|---|
| `shader_fix` solved | 1/3 | **3/3** |
| `shader_landing` solved | 2/3 | **3/3** |
| Silently wrong | 3 | 0 |
| `shader_fix`: time per run | 78 to 364 s | 41 to 50 s |
| `shader_fix`: tokens per run | about 575k | 74k to 95k |

- **The reported case reproduces.** In two `shader_fix` runs without a browser, the model handed in a page whose shader still did not compile. With the tool it read the compiler error with its line number and fixed all three causes.
- **The model knows it is blind.** Without the tool it went looking for a browser in most runs. In a first pass it started Chrome and Edge through the shell, which opened keychain dialogs on the desktop; since then the sandbox denies browser starts for the model's own commands. In one later run it downloaded its own Chromium with `playwright-core` and built its own browser test: that is the single `shader_fix` run solved "without" a browser.
- **The console is not enough.** The silent fault (frozen animation) only appears once the loud one (compile error) is fixed, and only a comparison of two frames shows it.
- **"Solved" means technically sound, not well designed.** Screenshots of accepted pages show misaligned headings that no test noticed. One `shader_landing` run failed by a single pixel of canvas height.
- Pitfalls on macOS: Chrome hangs silently on the keychain inside the sandbox without `--use-mock-keychain`; WebGL clears its buffer after drawing, so reading pixels needs `preserveDrawingBuffer`; a Chrome window is never narrower than 500 px, so the phone check loads the page in an iframe of the exact size.

Small sample: three runs per cell, one model, one harness. Raw data: `results/shader-blind-coder-think-low-splash.jsonl` and `results/shader-blind-browser-coder-think-low-splash.jsonl`.

**From test bench to agent.** `agent.py` takes a free task instead of a prepared one: it works on a copy in the sandbox with `Coder`, the search tool and `browser_check`, and lists the changed files. Without prepared tests, acceptance is limited to what can be checked without knowing the task: the model's own tests and every HTML page in the browser. A first run built a sourced landing page in under seven minutes; one run says nothing about reliability, and nobody checks the content.

## Proof: the web search tool built by Qwen4 works

In `web_search_tool`, Qwen4 on Splash (4-bit) wrote `tools/web_search.py` itself (61 lines: argument validation, error handling) and used it in all three runs; the answers cite python.org. After the runs, the three tools were called unchanged in the sandbox with a question they had never seen ("When and where is the 2030 FIFA World Cup?") and each returned three real hits with URLs. An example: [`examples/qwen4-splash-4bit_web_search_tool/`](examples/qwen4-splash-4bit_web_search_tool/).

## Run it yourself

```bash
uv sync
uv run harness.py selftest                     # hard tasks without a model: start red, reference solution green

# Qwen4 on Splash (needs splash-m1, see docs/STUDIE.md), realistic mode
uv run harness.py splash-serve                 # own terminal
uv run harness.py run --suite hard --endpoint splash --harness coder --blind --repeat 3
SPLASH_REASONING=low uv run harness.py run --suite hard --endpoint splash --harness coder --blind --repeat 3 --label hard-blind-coder-think-low-splash

# Claude on Azure Foundry (needs an Anthropic deployment and the az CLI, costs money)
uv run harness.py run --suite hard --endpoint azure-haiku --harness coder --blind --repeat 3
python costs.py hard-blind-coder-azure-haiku haiku

uv run harness.py compare results/hard-blind-coder-splash.jsonl results/hard-blind-coder-azure-haiku.jsonl

# Browser check (needs Google Chrome): the two shader tasks without and with the tool browser_check
SPLASH_REASONING=low uv run harness.py run --endpoint splash --harness coder --blind --task shader_fix --task shader_landing --repeat 3 --label shader-blind-coder-think-low-splash
SPLASH_REASONING=low uv run harness.py run --endpoint splash --harness coder --blind --browser --task shader_fix --task shader_landing --repeat 3 --label shader-blind-browser-coder-think-low-splash
python browser_probe.py tasks/shader_fix/repo --select a.cta   # the probe alone, no model: shows the planted faults

# Free task with the agent (search tool and browser check included)
uv run agent.py "Baue eine Landing Page ..." --name seite --three --sources QUELLEN.md
```

`web_search_tool`, `shader_landing` and `agent.py` need `TAVILY_API_KEY`, oMLX needs `LLM_API_KEY` (`.env` is read). Do not start runs in parallel: they share the GPU and distort each other's timings.

## Repository layout

| Path | Content |
|---|---|
| `harness.py` | own tool loop, sandbox, tasks, checks, blind scoring, CLI |
| `pai_harness.py` | the same tasks through pydantic-ai-harness (`pai`, all `coder*` variants, Azure/Anthropic models with throttling) |
| `werkzeug_rahmen.py` | runs coding tools (opencode, Claude Code, Hermes Agent, Pi, a DIY pydantic-ai coder) on the same tasks under equal conditions: same sandbox, output and context limits, no temperature, blind scoring; optional submission check (`--abgabe`) and browser check (`--browser`) |
| `autoresearch/` | an overnight tuning loop after Karpathy's autoresearch: `program.md` (instructions for the driving agent), `strategie.md` (the only file it may change: working rules for the DIY coder), `schnell.py` (fast scoring, several runs in parallel), `saetze.toml` (training and held-out task sets of the `mini` suite) |
| `browser_probe.py` | loads a page in headless Chrome and reports what only a browser sees |
| `agent.py` | `Coder` on a free task, with search tool and browser check |
| `costs.py` | token usage and cost per run from transcripts |
| `tasks/` | task sets: `legacy` (test files) and `hard` (one folder per task: `task.toml`, `repo/`, `hidden/`, `solution/`) |
| `results/*.jsonl` | one line per run with all metrics (raw data behind every number) |
| `examples/` | four full transcripts: Qwen4 solving and failing `logstats`, Qwen4 building the search tool, Haiku solving `logstats` |
| `docs/STUDIE.md` | the complete study in German |
| `harness.txt` | old harness draft, the repair target of the `legacy` set (keeps its bugs on purpose) |

Full run folders (`runs/`, ~70 MB of transcripts) are not in the repository.

## Addendum: a second model and Splash vs oMLX on the same day (2026-12-12)

Plain `coder`, `--blind`, 3 runs each, tasks `config_report`, `logstats`, `shop_totals` (`web_search_tool` left out:
no Tavily key set). Inkling 2 Mini ran as the Unsloth GGUF `UD-Q4_K_M` on `splash-m1` 1.7.7 with its DFlash2 draft;
it always thinks (lowest level `minimal`). oMLX 0.8.5 ran the same Qwen4 `oQ4e-mtp` weights as Splash.

| Model, server, thinking | Solved | Silently wrong | s/run | Tokens/run | Steps |
|---|---|---|---|---|---|
| Inkling 2 Mini, Splash, `minimal` | 9/9 | 0 | 43 | 47k | 7.0 |
| Inkling 2 Mini, Splash, `low` | 9/9 | 0 | 42 | 41k | 6.6 |
| Qwen4 4-bit, Splash, off | 9/9 | 0 | 44 | 97k | 12.0 |
| Qwen4 4-bit, Splash, `low` | 9/9 | 0 | 42 | 53k | 8.0 |
| Qwen4 4-bit, **oMLX**, off | 8/9 | 1 | **83** | 187k | 16.1 |

- **Splash vs oMLX:** the same weights take almost twice as long per run on oMLX, with one silently wrong result.
  Decode speed is about equal; the gap is time to first token and prompt processing, which an agent pays every step.
- **Inkling vs Qwen4:** a tie on these tasks. Qwen4 processes prompts faster but, without thinking, needs almost
  twice the steps; Inkling gets there in about seven.

Details in [`docs/STUDIE.md`](docs/STUDIE.md) (German).

## Addendum: Pi and the five hardest tasks (2026-12-15)

Pi 1.10.0 (pi.dev, a minimal harness with four tools and a short system prompt) ran in the same frame as the other tools: Qwen4 on Splash, thinking `low`, 64k context, sandbox closed, no submission check, 5 runs on each of the five tasks the DIY coder found hardest (`js_bug`, `go_feature`, `tabelle_stunde`, `landing_profi`, `lager_umbau`). It solved **11 of 25**; the other 14 were silent wrong results, each missing one or two hidden edge cases (`results/pi-grenzfaelle-qwen4-think-low-aus32k-zu-1215.jsonl`). On the same tasks the DIY coder solved 13/25 with its submission check and 18/25 with the check plus a red-first rule. With the frame's submission check (`--abgabe`, tests green before the answer is accepted, 2 runs per task) Pi solved **5 of 10** with 5 silent wrong (`results/pi-abgabe-grenzfaelle-qwen4-think-low-aus32k-zu-1215.jsonl`): its own tests were green, so the check accepted answers that still missed the hidden edge case. The check only helps when the agent also has to write tests that catch the problem (the DIY coder's red-first rule).

## Addendum: a mini sweep (2026-12-15)

After SWE-sweep (arXiv 2611.35250, agents must find bugs without any hint), two small sweep tasks (`suite = "sweep"`): `sweep_vereinskasse` (4 modules, 5 bugs, the contract of each in a docstring) and `sweep_ausleihe` (12 modules, 418 lines, 6 bugs whose rule is only in `README.md`, `docs/REGELN.md`, another module or an expected example report, plus 4 decoys: odd but correct code, each guarded by a hidden `test_koeder_*`). Visible tests are green at start; the prompt only says "find and fix as many bugs as you can, name each". The DIY coder with Qwen4 on Splash fixed all bugs in all 3 runs of each task, touched no decoy, broke nothing, and its list of fixes matched the hidden tests (`results/diy-sweep-*-1215.jsonl`; 44–81 s and 117–263 s per run). With written rules and an expected output the bugs are findable; real SWE-sweep repos lack both and are far larger.

Two general working rules against the systematic misses of `js_bug` (negative zero) and `go_feature` (invalid `-soll`) solved 1 of 2 runs on each (`autoresearch/strategie-grenzfaelle.md`, `results/diy-regeln-grenzfaelle-*`): too few runs to show an effect. The failed `js_bug` run guarded against `-0` but before rounding; the failed `go_feature` run did not test `NaN`/`Inf`, which `strconv.ParseFloat` accepts.

## Next: autoresearch for the working rules

`autoresearch/` prepares an overnight loop after [karpathy/autoresearch](https://github.com/karpathy/autoresearch): a coding agent changes only the DIY coder's working rules (`strategie.md`), scores them on a training set of 16 small tasks with one hidden edge case each (`suite = "mini"`), keeps improvements with git and reverts the rest. The submission check, the tasks and the hidden tests stay fixed. A held-out set of 8 tasks that the loop never runs decides at the end. Not run yet.

## Caveats

- Three runs per task are enough to see failure patterns, not to rank close variants; 9, 10 and 11 of 12 are within noise.
- One machine (M1 Ultra, 64 GB), one model family, four tasks (plus two shader tasks in the addendum, measured with one configuration only).
- Electricity cost is an estimate (100 W assumed), not a measurement. Claude costs are list prices computed from token counts, not yet checked against the Azure bill.
- Model names and dates are as of December 2026.

## License

[MIT](LICENSE): free to use, change and share, including commercially.
