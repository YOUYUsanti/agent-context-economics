"""Offline JSONL agent-log auditor for developers' own local logs."""
from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List


def _extract_tokens(ev: Dict[str, Any]) -> tuple[int, int, int]:
    """Support generic Antigravity / Claude Code / OpenAI-style JSONL token schemas."""
    usage = ev.get("usage") if isinstance(ev.get("usage"), dict) else {}
    inp = int(ev.get("input_tokens") or usage.get("input_tokens") or usage.get("prompt_tokens") or 0)
    cache = int(
        ev.get("cache_read_tokens")
        or usage.get("cache_read_input_tokens")
        or usage.get("cached_tokens")
        or 0
    )
    out = int(ev.get("output_tokens") or usage.get("output_tokens") or usage.get("completion_tokens") or 0)
    return inp, cache, out


def _scan_jsonl_file(path: Path) -> Dict[str, Any]:
    steps = 0
    tot_inp = tot_cache = tot_out = max_ctx = 0
    read_paths: Counter[str] = Counter()
    compactions = 0
    prev_ctx = 0

    with path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if not isinstance(ev, dict):
                continue
            inp, cache, out = _extract_tokens(ev)
            ctx = inp + cache
            if ctx > 0:
                steps += 1
                tot_inp += inp
                tot_cache += cache
                tot_out += out
                max_ctx = max(max_ctx, ctx)
                if prev_ctx > 100000 and (prev_ctx - ctx) > 40000:
                    compactions += 1
                prev_ctx = ctx
            for tc in (ev.get("tool_calls") or []):
                if not isinstance(tc, dict):
                    continue
                name = str(tc.get("name") or "")
                if name in ("read_file", "view_file", "Read"):
                    args = tc.get("args") or tc.get("input") or {}
                    if isinstance(args, dict):
                        fp = str(args.get("Path") or args.get("AbsolutePath") or args.get("file_path") or args.get("path") or "")
                        if fp:
                            read_paths[fp] += 1

    total_reads = sum(read_paths.values())
    dup_reads = sum(cnt - 1 for cnt in read_paths.values() if cnt > 1)
    return {
        "steps": steps,
        "tot_inp": tot_inp,
        "tot_cache": tot_cache,
        "tot_out": tot_out,
        "max_ctx": max_ctx,
        "compactions": compactions,
        "total_reads": total_reads,
        "dup_reads": dup_reads,
    }


def run(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ace_cli.py audit", description="Audit your own local JSONL coding-agent logs (100% offline).")
    ap.add_argument("--logs-dir", type=Path, required=True, help="Directory containing *.jsonl agent transcripts")
    ap.add_argument("--min-steps", type=int, default=5, help="Ignore sessions with fewer than N model steps (default: 5)")
    args = ap.parse_args(argv)

    if not args.logs_dir.exists():
        print(f"Directory not found: {args.logs_dir}")
        return 2

    files = sorted(args.logs_dir.rglob("*.jsonl"))
    rows = []
    for p in files:
        st = _scan_jsonl_file(p)
        if st["steps"] >= args.min_steps:
            rows.append(st)

    if not rows:
        print(f"No qualifying *.jsonl transcripts (>= {args.min_steps} model steps) found under {args.logs_dir}.")
        return 0

    tot_prompt = sum(r["tot_inp"] + r["tot_cache"] for r in rows)
    tot_cache = sum(r["tot_cache"] for r in rows)
    tot_reads = sum(r["total_reads"] for r in rows)
    dup_reads = sum(r["dup_reads"] for r in rows)
    peaks = [r["max_ctx"] for r in rows]
    compactions = sum(r["compactions"] for r in rows)

    print("=== LOCAL AGENT LOG HEALTH AUDIT (100% OFFLINE) ===")
    print(f"  Qualifying sessions   : {len(rows)} (from {len(files)} jsonl files)")
    print(f"  Total prompt tokens   : {tot_prompt / 1e6:.2f}M")
    print(f"  Overall cache hit     : {tot_cache / max(1, tot_prompt) * 100:.1f}%")
    print(f"  Peak context (avg/med): {statistics.mean(peaks) / 1000:.1f}k / {statistics.median(peaks) / 1000:.1f}k (max={max(peaks) / 1000:.1f}k)")
    print(f"  Hard compaction drops : {compactions}")
    if tot_reads:
        print(f"  Duplicate file reads  : {dup_reads}/{tot_reads} ({dup_reads / tot_reads * 100:.1f}% redundant reads)")
    else:
        print("  Duplicate file reads  : N/A (no file-read tool calls detected in schema)")
    return 0
