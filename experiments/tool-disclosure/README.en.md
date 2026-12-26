# All 24 tools, 10/10 in both arms, 47.84% fewer tokens

[Methods and worked example (中文)](PROCESS.md) · [Video and release](https://github.com/YOUYUsanti/agent-context-economics/releases/tag/tool-disclosure-v2) · [Chinese report](README.md) · [20 runs](runs.csv) · [Protocol](protocol.py) · [Observations](observations.json)

**Providing tool definitions on demand cut total usage from 56,110 to 29,266 tokens, a saving of 26,844.** Even when we kept only the three prompts requiring reads, the reduction was 38.50%. Mean time per answer rose by 1.35 seconds in this small comparison.

Two fixed, standalone functions provided identical access to 24 synthetic read-only functions in four groups. The eager condition supplied every function definition up front. The on-demand condition supplied the group directory and let the model fetch definitions with list_group before using read_record. We measured this application-level choice. Native tool search was outside the experiment.

We ran five synthetic film-production prompts twice in separate ephemeral isolated sessions and reversed the within-pair order on round two. The recorded setup used Codex CLI 0.179.0, model ID gpt-6.3-astra, low effort. Each session had a ceiling of four tool requests, five generations and 60 seconds. No reruns.

| Measure | Eager | On demand |
|---|---:|---:|
| Exact final text and required evidence | 10/10 | 10/10 |
| Whole-session tokens | 56,110 | 29,266 |
| Uncached input | 31,112 | 14,886 |
| Discovery requests / synthetic reads | 0 / 8 | 8 / 8 |
| Mean wall time for the turn | 6.12 s | 7.47 s |

Savings were 81.05% for no reads, 49.56% for one group and 24.02% for two. Each pair had complete metering and correct answers. We use the ratio of group totals and the last cumulative count per session. Timing includes network and tool handling. Token savings do not predict subscription charges. Five distinct prompts and one two-group case cannot establish general quality or a threshold.

Run `python -I -B -X utf8 verify.py` here with Python 3.10+ to check the data offline. The verifier reconciles per-generation increments against final totals, checks the two orders, rebuilds the tool path on synthetic records and tests negative controls. It trusts the recorded exact-answer and return checks. Neither original assistant text nor a model client is distributed. No account, dependencies or network required. The included visual source has its own [credits and instructions](film/README.md).

## Inspect a run

Run `python -I -B -X utf8 trace.py --run 7` in this directory for the cross-group example. The model first opened the continuity group and looked up scene SC-33. It then opened the props group and used the returned ID to retrieve the inscription. Compare run 8, which started with all definitions. Use `--show-input` to see the reconstructed experiment instructions and definitions, or `--all` for the 20 recorded runs. Expected strings come from synthetic fixtures. This is an offline inspection of saved measurements.

Three earlier session creation attempts returned `-32600` before any model turn. We excluded them from the 20 runs. Version-specific source checks showed that this isolated fixed catalog required standalone functions while deferred functions needed a namespace. The exact last error was not retained. We kept isolation and two fixed entry points in both arms, then varied the disclosure of 24 synthetic operations inside the application. See the [source references](EVIDENCE.md) and [procedure](PROCESS.md).
