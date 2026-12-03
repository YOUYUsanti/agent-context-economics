# Three-Layer Inline Side-Ask Specification

**Goal**: Enable developers to ask mid-stream clarification questions without bloating or poisoning the main coding thread, while pushing token savings from **~40%** up to **72%–76%+** by preventing unnecessary history-slice reads.

---

## 1. Architecture: Three Progressive Context Layers

Instead of either (A) dumping the full parent transcript into a forked window (expensive) or (B) stripping all tools like `/btw` (unable to verify docs/code), pack every side-ask prompt into **three strictly bounded layers**:

| Layer | Payload | Target Size | Purpose |
| :--- | :--- | :---: | :--- |
| **Layer 1 · Distilled Parent Digest** | Last 1–3 parent turns compressed to `{question_summary, conclusion_summary}` (tool noise stripped) | `<= 600 tokens` | Orients the side-ask agent to the parent goal without paying for raw logs |
| **Layer 2 · Highlighted Focus Snippet** | Exact text/code block highlighted by the user right before invoking Side-Ask | `<= 1,200 chars` | **Key lever for 1-step direct answers** — gives the exact concept/formula/snippet so the agent does NOT need to call `read_file` on history slices |
| **Layer 3 · Immutable Time-Sealed Slice Pointer** | Read-only path to a frozen parent snapshot (`fork_upto_T<k>.jsonl`) loaded **only on demand** | `~40 tokens` (pointer only) | Guarantees lossless fallback for deep follow-ups while costing ~0 tokens when Layer 2 suffices |

---

## 2. Reference Prompt Template

```markdown
[ISOLATED SIDE-ASK SESSION — READ-ONLY BY DEFAULT]
You are answering a side question spawned from an active parent session.
Rules:
1. Do NOT modify workspace files unless the user explicitly instructs you to edit code.
2. Answer directly from the Highlighted Focus Snippet + Parent Digest whenever sufficient (1-step direct answer minimizes token overhead).
3. Only read the Immutable Parent Slice file if critical code/details are genuinely missing from the snippet below.

### Parent Digest (Up to Turn {{ANCHOR_TURN}}, tool noise stripped)
{{DISTILLED_RECENT_TURNS}}

### Highlighted Focus Snippet (<= 1,200 chars)
> {{HIGHLIGHTED_SELECTION}}

### On-Demand Lossless Slice Pointer (Do NOT read unless needed)
`{{SLICE_PATH}}`

---
### User's Side Question
{{USER_QUESTION}}
```

---

## 3. Routing Decision Table (When to Side-Ask vs. Stay In-Thread)

| Parent Context $C$ | Question Type | Recommended Route | Why |
| :--- | :--- | :---: | :--- |
| `< 25k tokens` (Turn 1) | Any quick question | **Stay In-Thread** | Below the `~25.4k` admission ticket of opening a new isolated window |
| `>= 25k tokens` (Turn 2+) | Concept check, formula explanation, web verification, design trade-off | **Side-Ask + Highlight 1,200 chars** | Saves `67%–76%` tokens under real cross-turn cache misses & keeps main thread clean |
| Any size | Deep refactor tightly coupled to 10+ live edited files | **Stay In-Thread** | Isolated window would pay to re-read all 10+ files, erasing savings |
