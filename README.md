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
```

`web_search_tool` needs `TAVILY_API_KEY`, oMLX needs `LLM_API_KEY` (`.env` is read). Do not start runs in parallel: they share the GPU and distort each other's timings.

## Repository layout

| Path | Content |
|---|---|
| `harness.py` | own tool loop, sandbox, tasks, checks, blind scoring, CLI |
| `pai_harness.py` | the same tasks through pydantic-ai-harness (`pai`, all `coder*` variants, Azure/Anthropic models with throttling) |
| `costs.py` | token usage and cost per run from transcripts |
| `tasks/` | task sets: `legacy` (test files) and `hard` (one folder per task: `task.toml`, `repo/`, `hidden/`, `solution/`) |
| `results/*.jsonl` | one line per run with all metrics (raw data behind every number) |
| `examples/` | four full transcripts: Qwen4 solving and failing `logstats`, Qwen4 building the search tool, Haiku solving `logstats` |
| `docs/STUDIE.md` | the complete study in German |
| `harness.txt` | old harness draft, the repair target of the `legacy` set (keeps its bugs on purpose) |

Full run folders (`runs/`, ~70 MB of transcripts) are not in the repository.

## Caveats

- Three runs per task are enough to see failure patterns, not to rank close variants; 9, 10 and 11 of 12 are within noise.
- One machine (M1 Ultra, 64 GB), one model family, four tasks.
- Electricity cost is an estimate (100 W assumed), not a measurement. Claude costs are list prices computed from token counts, not yet checked against the Azure bill.
- Model names and dates are as of December 2026.

## License

[MIT](LICENSE): free to use, change and share, including commercially.
