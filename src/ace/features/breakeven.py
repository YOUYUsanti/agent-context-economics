"""Side-Ask vs Inline-Quote dual-regime break-even calculator & empirical summary."""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import List


def _default_side_ask_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "anonymized_side_ask_telemetry.json"


def compute_breakeven(
    aside_admission_inp: float,
    aside_3step_ecu_inp: float,
    quote_q_tokens: float = 300.0,
    answer_out_tokens: float = 3000.0,
    out_weight: float = 4.0,
    cache_weight: float = 0.10,
    ideal_uncached_tail: float = 2050.0,
    remaining_turns: int = 0,
) -> dict:
    """Compute exact break-even main-thread context C* under Real vs Ideal Cache regimes."""
    qa_bloat = quote_q_tokens + answer_out_tokens
    aside_1step_ecu = aside_admission_inp + out_weight * answer_out_tokens
    aside_3step_ecu = aside_3step_ecu_inp + out_weight * answer_out_tokens

    # Regime A (Real-world cross-turn cache miss):
    # Arm1 ECU = (C + quote_q) + out_weight*out + R * qa_bloat
    real_1step_c_star = max(0.0, aside_1step_ecu - quote_q_tokens - out_weight * answer_out_tokens - remaining_turns * qa_bloat)
    real_3step_c_star = max(0.0, aside_3step_ecu - quote_q_tokens - out_weight * answer_out_tokens - remaining_turns * qa_bloat)

    # Regime B (Idealized persistent prefix cache with tail miss + cached future turns):
    # Arm1 ECU = tail + quote_q + cache_weight*(C - tail) + out_weight*out + R * cache_weight * qa_bloat
    base_b = ideal_uncached_tail * (1.0 - cache_weight) + quote_q_tokens + out_weight * answer_out_tokens + remaining_turns * cache_weight * qa_bloat
    ideal_1step_c_star = max(0.0, (aside_1step_ecu - base_b) / cache_weight)
    ideal_3step_c_star = max(0.0, (aside_3step_ecu - base_b) / cache_weight)

    return {
        "remaining_turns": remaining_turns,
        "real_1step_c_star": int(round(real_1step_c_star)),
        "real_3step_c_star": int(round(real_3step_c_star)),
        "ideal_1step_c_star": int(round(ideal_1step_c_star)),
        "ideal_3step_c_star": int(round(ideal_3step_c_star)),
    }


def run(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ace_cli.py breakeven", description="Side-Ask vs Inline-Quote break-even economics.")
    ap.add_argument("--data", type=Path, default=_default_side_ask_path(), help="Path to anonymized_side_ask_telemetry.json")
    ap.add_argument("--ctx", type=int, default=100000, help="Main-thread context size C to compare savings (default: 100000)")
    ap.add_argument("--cache-weight", type=float, default=0.10, help="Cached input multiplier (default: 0.10)")
    ap.add_argument("--out-weight", type=float, default=4.0, help="Output token multiplier (default: 4.0)")
    args = ap.parse_args(argv)

    d = json.loads(args.data.read_text(encoding="utf-8"))
    asides = d["aside_sessions"]
    xturns = d["cross_turn_transitions"]

    step1_inps = [r["step1_input_tokens"] for r in asides]
    med_adm = statistics.median(step1_inps)
    one_step = [r for r in asides if r["turn1_steps"] == 1]
    three_step = [r for r in asides if r["read_history_slice"] and 2 <= r["turn1_steps"] <= 4]

    med_3step_inp_ecu = (
        statistics.median([r["turn1_total_input"] + args.cache_weight * r["turn1_total_cache"] for r in three_step])
        if three_step else 57553.0
    )

    zero_cache = sum(1 for r in xturns if r["next_turn_step1_cache"] == 0)
    inline_quotes = [r for r in xturns if r["is_inline_quote"]]
    inline_zero = sum(1 for r in inline_quotes if r["next_turn_step1_cache"] == 0)

    print("=== EMPIRICAL SIDE-ASK & CROSS-TURN CACHE TELEMETRY ===")
    print(f"  Side-ask sessions observed      : {len(asides)}")
    print(f"  Step-1 admission input (median) : {int(med_adm):,} tokens (P10={int(sorted(step1_inps)[max(0, len(step1_inps)//10)]):,}, P90={int(sorted(step1_inps)[min(len(step1_inps)-1, int(len(step1_inps)*0.9))]):,})")
    print(f"  1-step direct answers observed  : {len(one_step)} (median raw inp={int(statistics.median([r['turn1_total_input'] for r in one_step])):,})")
    print(f"  2-4 step slice-reading asides   : {len(three_step)} (median input-ECU={int(med_3step_inp_ecu):,})")
    print(f"  All-aside slice-read rate       : {sum(1 for r in asides if r['read_history_slice'])/max(1,len(asides))*100:.1f}%")
    print(f"  Cross-turn transitions observed : {len(xturns)} | zero-cache={zero_cache}/{len(xturns)} ({zero_cache/max(1,len(xturns))*100:.1f}%)")
    if inline_quotes:
        print(f"  Inline-quote turns observed     : {len(inline_quotes)} | zero-cache={inline_zero}/{len(inline_quotes)} ({inline_zero/len(inline_quotes)*100:.1f}%)")

    print("\n=== BREAK-EVEN MAIN-THREAD CONTEXT C* (Below C*: Inline Quote wins; Above C*: Side-Ask wins) ===")
    print(f"  {'Future Turns (R)':<18} | {'Real Regime (1-step)':>20} | {'Real Regime (3-step)':>20} | {'Ideal Cache (1-step)':>20} | {'Ideal Cache (3-step)':>20}")
    print("  " + "-" * 108)
    for r_turns in (0, 3, 5, 10):
        res = compute_breakeven(
            aside_admission_inp=med_adm,
            aside_3step_ecu_inp=med_3step_inp_ecu,
            out_weight=args.out_weight,
            cache_weight=args.cache_weight,
            remaining_turns=r_turns,
        )
        print(
            f"  R = {r_turns:<14d} | {res['real_1step_c_star']:>16,d} tok | {res['real_3step_c_star']:>16,d} tok "
            f"| {res['ideal_1step_c_star']:>16,d} tok | {res['ideal_3step_c_star']:>16,d} tok"
        )

    # Point comparison at args.ctx
    c = args.ctx
    q_tok, out_tok = 300.0, 3000.0
    aside_1_raw = med_adm + out_tok
    aside_1_ecu = med_adm + args.out_weight * out_tok
    print(f"\n=== POINT COMPARISON AT MAIN CONTEXT C = {c:,} TOKENS (1-Step Direct Side-Ask vs Inline Quote) ===")
    for r_turns in (0, 5):
        arm1_raw = c + q_tok + out_tok + r_turns * (q_tok + out_tok)
        arm1_real_ecu = (c + q_tok) + args.out_weight * out_tok + r_turns * (q_tok + out_tok)
        save_raw = (1.0 - aside_1_raw / arm1_raw) * 100.0
        save_ecu = (1.0 - aside_1_ecu / arm1_real_ecu) * 100.0
        print(
            f"  R={r_turns} future turns | Raw tokens: {int(arm1_raw):,} -> {int(aside_1_raw):,} ({save_raw:+.1f}% saved) "
            f"| Billing-ECU (Real): {int(arm1_real_ecu):,} -> {int(aside_1_ecu):,} ({save_ecu:+.1f}% saved)"
        )
    return 0
