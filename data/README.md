# Anonymized Telemetry Dataset (`data/`)

All files in this directory are **100% pure-numeric anonymized telemetry** extracted from real IDE coding-agent workloads.

## Zero-PII Guarantee

Every dataset file contains **zero**:
- conversation text, prompts, or code snippets
- filenames, directory paths, or OS usernames
- original conversation UUIDs or real wall-clock timestamps
- API keys, tokens, or email addresses

You can verify this deterministically at any time by running:

```bash
python ace_cli.py privacy
```

## File Dictionary

| File | Records | Description |
| :--- | :---: | :--- |
| `anonymized_sessions_430.json` | 430 sessions | Aggregate per-session telemetry (`steps`, `user_turns`, `planner_calls`, `total_input`, `total_cache`, `total_output`, `max_ctx`, `cache_rate_pct`, `tool_char_pct`, anonymized tool category counts). |
| `anonymized_coding_traces_195.jsonl` | 195 sessions (8,030 steps) | Step-by-step pure-numeric token & latency trajectories (`ctx`, `inp`, `cache`, `out`, `lat`, `ttl_miss`, `compaction`, `tool_chars`, `eph_chars`) for deterministic policy replay. |
| `anonymized_side_ask_telemetry.json` | 95 side-asks + 63 cross-turn transitions | Admission input distributions, slice-read flags, and cross-turn cache hit ratios for break-even modeling. |
