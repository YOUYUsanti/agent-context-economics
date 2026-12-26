# Agent Context Economics (ACE)

> **[24 tools, 47.84% fewer tokens, 10/10 in both arms](./experiments/tool-disclosure/README.en.md)** · Five synthetic tasks, two rounds with reversed order. Includes [step-by-step evidence](./experiments/tool-disclosure/PROCESS.md), [20 sanitized runs](./experiments/tool-disclosure/runs.csv), offline replay and a [36-second film](https://github.com/YOUYUsanti/agent-context-economics/releases/tag/tool-disclosure-v2).

> **[18 paired tasks and a Codex disclosure experiment](./experiments/tool-context/README.md)** · 399,968 fewer tokens in a text-only comparison. Includes six original puzzles, a local verifier and a 28-second film. This dataset is separate from the programming telemetry below.

**Empirical telemetry, break-even mathematics, and drop-in engineering specs for slashing LLM coding-agent token costs without breaking prefix caches.**

[简体中文完整报告 (README_CN.md)](./README_CN.md) | [Three-Layer Side-Ask Spec](./specs/three_layer_side_ask_spec.md) | [Pre-Diet + 160K Capsule Spec](./specs/pre_diet_160k_capsule_spec.md) | [Anonymized Dataset](./data/README.md)

> **Draft Status**: Local pre-release draft prepared for final review & publication. All benchmark tables below are **100% reproducible** from the included anonymized pure-numeric telemetry (`data/`) using standard-library Python 3 (zero external dependencies).

---

## Why This Repo Exists

Most "save 80% tokens!" LLM plugins rely on hand-waved demos. Meanwhile, breakthrough academic papers like **Context Language Models (CLMs)** (`arXiv:2609.37725`) assume you control the serving engine (e.g., custom **Suffix Cache Reuse / SCR** in SGLang).

What actually happens when you run long-horizon coding agents on **black-box commercial APIs**?

We audited **430 real-world IDE coding-agent sessions** (**1.57 billion** cumulative prompt tokens across 195 heavy coding sessions, 36 multi-agent audit sessions, 95 isolated side-ask sessions, and 63 multi-turn cache transitions) and found **three counter-intuitive economic realities**:

1. **Tool bloat—not chat—kills your context**: **97.2%** of transcript characters come from tool outputs, with duplicate re-reads of already-read files as a primary driver; latency doubles (`8.0s -> 18.0s` median per step) once context climbs into the `400k–500k` zone.
2. **Naive CLM breaks your 92.6% prefix cache**: On black-box APIs *without* Suffix Cache Reuse, in-place mid-context editing invalidates the 90%-discounted KV prefix cache and adds hundreds of extra edit round-trips—cutting wall-clock wait time by only **2.3%–3.2%**. By contrast, **Pre-Context Tool Diet + Proactive 160K Capsule Handoff** trims noise *before* it enters context (zero cache invalidation) and hands off cleanly at `160k` tokens—saving **39.9%–51.8% billing-weighted tokens**, **61.3%–73.3% server FLOPs**, and **8.3%–14.1% wall-clock time** today.
3. **The Side-Ask Break-Even Cliff (`25k` vs `232k`)**: When asking a quick clarification mid-session, opening an isolated **Side-Ask** window pays a fixed `~25.4k`-token admission tax (system prompt + skills + distilled parent summary + highlighted quote), while staying in-thread risks paying a **full uncached re-read** on cross-turn cache misses (observed in **56/63 = 88.9%** of cross-turn transitions, and **29/29 = 100%** of inline-quote follow-ups).
   - At a typical `100k`-token parent session, a **1-step direct Side-Ask** saves **72.5%–76.3% raw tokens** (**66.7%–71.0% billing-weighted ECU**).
   - **The hidden trap**: If the side-ask lacks a highlighted passage and calls `read_file` on history slices (`80%` of unguided side-asks do!), its break-even point more than doubles (`25k -> 59k`), eroding savings from `75%+` down to `~40%`.

---

## Reproducible Benchmark Tables

### 1. Controlled Replay on 195 Real Coding Sessions (`cache_weight = 0.10`, `out_weight = 4.0`)

All policies inherit the exact same empirical `4.16%` TTL cache-miss events and empirical OLS step latency model (`step_sec = 7.16 + 1.50*(ctx/100k) + 4.74*(fresh/100k) + 5.45*(out/1k)`, fitted on `n = 7,695` real steps):

| Policy | Prompt Sum | Cache Hit | Billing-Weighted ECU (`0.1x`) | Billing-Weighted ECU (`0.25x`) | Server FLOPs Proxy | Est. Wait Time | Avg Peak Ctx | Extra Edit Calls |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline** (append-only, hard drop at 500k) | 1,571.5M | 92.6% | 310.2M | 528.6M | 574.4M | 42.48h | 233.7k | 0 |
| **Naive CLM (No SCR, frequent edit)** | 739.7M (-52.9%) | 85.0% | 224.0M (-27.8%) | 318.3M (-39.8%) | 277.1M (-51.8%) | 41.14h (-3.2%) | 113.9k | 798 |
| **Paper CLM + SCR** (requires custom serving) | 705.3M (-55.1%) | 87.9% | 197.8M (-36.2%) | 290.8M (-45.0%) | 230.7M (-59.8%) | 41.32h (-2.7%) | 89.8k | 1,040 |
| **Pre-Context Tool Diet only** | 1,316.1M (-16.3%) | **93.0%** | 263.3M (-15.1%) | 446.9M (-15.5%) | 438.2M (-23.7%) | 41.10h (-3.2%) | 181.1k | 0 |
| **Hybrid: Tool Diet + 160K Capsule (Ours)** | 742.0M (-52.8%) | 90.6% | **186.6M (-39.9%)** | **287.3M (-45.6%)** | **222.3M (-61.3%)** | **38.97h (-8.3%)** | 119.9k | 161 |

On heavier slices, **Hybrid Tool Diet + 160K Capsule** widens the lead:
- **36 Multi-Agent Audit Sessions**: `-46.1%` Billing ECU | `-67.9%` FLOPs | `-10.6%` Wait Time | Peak `334.7k -> 144.7k`
- **Top 15 Heaviest Sessions**: `-51.8%` Billing ECU | `-73.3%` FLOPs | `-14.1%` Wait Time | Peak `484.2k -> 158.8k`

### 2. Side-Ask vs. Inline-Quote Dual-Regime Break-Even Threshold $C^*$

Below $C^*$, **Inline Quote** in the parent thread is cheaper; above $C^*$, an isolated **Side-Ask** wins (and preserves zero context pollution in the parent thread):

| Remaining Main Turns ($R$) | Real Regime · 1-Step Direct | Real Regime · 3-Step Slice Read | Ideal 95% Cache · 1-Step Direct | Ideal 95% Cache · 3-Step Slice Read |
| :---: | :---: | :---: | :---: | :---: |
| **$R = 0$** | **25,096 tok** | 58,848 tok | 232,510 tok | 570,029 tok |
| **$R = 3$** | **15,196 tok** | 48,948 tok | 222,610 tok | 560,129 tok |
| **$R = 5$** | **8,596 tok** | 42,348 tok | 216,010 tok | 553,529 tok |
| **$R = 10$** | **0 tok** | 25,848 tok | 199,510 tok | 537,029 tok |

---

## How This Compares to Existing Open-Source Work

| Project / Mechanism | Core Strength | Gap Addressed by ACE |
| :--- | :--- | :--- |
| **`dsh-side-chat`** (DeepSeek Harness plugins) | Highlight text to open an isolated side-chat pane | UI-focused; lacks cross-turn cache telemetry, break-even math, and 3-layer distilled-snapshot + on-demand slice architecture |
| **Claude Code `/btw`** | Reuses active prompt cache for ephemeral side Q&A | Disables all tools (read-only memory); ACE's side-ask allows web/file tools when needed while bounding admission cost via 1,200-char highlighted snippets |
| **`ContextBranch`** (`arXiv:2512.13914`) | Git-like conversation branching (~58% smaller active context) | Academic prototype; ACE provides black-box API prefix-cache economics, real 1.57B-token IDE telemetry, and a local CLI log auditor |
| **Meta CLM** (`arXiv:2609.37725`) | Model self-edits context file + custom Suffix Cache Reuse | Requires custom serving engine; ACE offers an immediate black-box alternative (`Tool Diet + 160K Capsule`) that preserves prefix cache |

---

## Quickstart (Zero External Dependencies · Python 3.9+)

```bash
# 1. Reproduce the 195-session CLM vs. Tool-Diet vs. 160K-Capsule controlled replay
python ace_cli.py replay

# 2. Reproduce the 95-session Side-Ask & 63-transition dual-regime break-even tables
python ace_cli.py breakeven --ctx 100000

# 3. Audit YOUR OWN local coding-agent JSONL logs (100% offline, zero upload)
python ace_cli.py audit --logs-dir /path/to/your/agent/logs

# 4. Run the zero-PII pre-publish privacy gate
python ace_cli.py privacy
```

---

## Honest Methodological Caveats & Boundaries

1. **Offline Controlled Replay, Not Live A/B Quality Eval**: The CLM vs. Capsule comparison replays real historical token & latency trajectories under controlled cache rules. It measures tokens, FLOPs proxy, and wall-clock latency—not live task pass-rate differences (a live A/B benchmark is planned for v0.2).
2. **Host-Specific Cross-Turn Cache Behavior**: The `88.9%` (`56/63`) cross-turn cache-miss rate reflects a real-world IDE agent host where dynamic system metadata / TTL windows frequently break cross-turn prefix caching. That is why we publish **both** regimes side-by-side (`25k` Real Regime vs. `232k` Ideal 95% Cache Regime) so every team can plug in their own provider's cache hit rate.
3. **When NOT to Use Side-Ask**: Skip isolated Side-Ask when (a) you are still on Turn 1 under `~25k–30k` tokens, or (b) the question is tightly coupled to 10+ live edited files that the isolated window would have to re-read from scratch.

---

## License

MIT License — see [LICENSE](./LICENSE).
