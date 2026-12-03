# Pre-Context Tool Diet + 160K Proactive Capsule Specification

**Goal**: Capture **80%–90%** of Meta CLM's long-horizon quality & compute benefits on **black-box commercial LLM APIs** today—without breaking the 92%+ prefix cache and without requiring custom inference servers.

---

## 1. Why In-Place Editing Fails on Black-Box APIs

When a coding agent edits or deletes turn #15 of a 60-turn transcript:
1. Every subsequent token in turns #16–#60 loses its KV prefix cache match (jumping from `0.1x–0.25x` cached input back to `1.0x` full prefill).
2. The model spends an extra LLM turn just to issue the context-edit command (`+798` to `+1,040` extra round-trips across 195 sessions).

**Core Design Principle**: *Never clean garbage after it enters the prefix cache. Filter it **before** append, and reset cleanly only at macro inflection points.*

---

## 2. Pillar A: Pre-Context Tool Diet (Zero Cache Invalidation)

Apply deterministic, zero-LLM-call filters **before** appending tool outputs to the message stream:

1. **Duplicate File-Read Guard**:
   - Track `(file_path, content_sha256, line_range)` already present in the active session window.
   - If the agent requests the exact same unchanged slice again, return a 3-line pointer (`[UNCHANGED: already read at step #14, sha256=..., 412 lines]`) instead of re-injecting 8,000 duplicate tokens (eliminates the single largest bloat source in our 430-session audit).
2. **Head-Tail-Error Terminal Trimming**:
   - For verbose test/build logs (`> 4,000 chars`), spill the raw output to a local scratch file and return:
     - First 20 lines + Last 40 lines + all lines matching error/traceback/FAIL patterns + full file path for targeted `read_file` if needed.
3. **Structured Diff Over Full File Echo**:
   - After `edit_file`, return a compact unified diff hunk rather than echoing the full rewritten file.

---

## 3. Pillar B: 160K Proactive Capsule Handoff (Zero Context Rot)

Instead of grinding through the `200k–500k` latency/rot swamp until the host hard-truncates at `500k`:

- **Soft Trigger**: When active context crosses **`160,000` tokens** (and a natural subtask boundary is reached), emit a **structured `<5KB` State Capsule** and continue in a fresh session seeded only with `base_system + capsule`.
- **Mandatory Capsule Schema (`<= 5KB`)**:

```markdown
# Session Handoff Capsule (v1)
- **Objective**: <1-sentence goal & Definition of Done>
- **Completed & Verified**:
  - <file_path>: <exact symbol/behavior changed + test command & exit status>
- **Active Working Set (Exact Coordinates)**:
  - <file_path#Lstart-Lend>: <why it matters>
- **Hard Constraints & Failed Paths (Do NOT Retry)**:
  - <constraint or dead-end + root cause>
- **Next Immediate Step**: <single concrete action>
```

---

## 4. Measured Impact (Reproducible via `python ace_cli.py replay`)

| Workload Slice | Billing ECU Savings (`0.1x` cache) | Server FLOPs Savings | Wall-Clock Time Saved | Peak Context |
| :--- | :---: | :---: | :---: | :---: |
| All 195 Coding Sessions | **-39.9%** (`-45.6%` at `0.25x`) | **-61.3%** | **-8.3%** | `233.7k -> 119.9k` |
| 36 Multi-Agent Audit Sessions | **-46.1%** | **-67.9%** | **-10.6%** | `334.7k -> 144.7k` |
| Top 15 Heaviest Sessions | **-51.8%** | **-73.3%** | **-14.1%** | `484.2k -> 158.8k` |
