"""Controlled replay: Baseline vs CLM (No SCR / With SCR) vs Tool-Diet vs Hybrid 160K Capsule."""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any, Dict, List, Tuple


def _default_trace_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "anonymized_coding_traces_195.jsonl"


def _fit_ols(samples: List[Tuple[int, int, int, float]]) -> Tuple[float, float, float, float]:
    """Fit step_sec = b0 + b1*(ctx/100k) + b2*(fresh_inp/100k) + b3*(out/1k)."""
    m = [[0.0] * 4 for _ in range(4)]
    v = [0.0] * 4
    for ctx, inp, out, dt in samples:
        x = [1.0, ctx / 1e5, inp / 1e5, out / 1e3]
        for i in range(4):
            v[i] += x[i] * dt
            for j in range(4):
                m[i][j] += x[i] * x[j]
    aug = [m[i] + [v[i]] for i in range(4)]
    for i in range(4):
        piv = aug[i][i]
        for j in range(i, 5):
            aug[i][j] /= piv
        for k in range(4):
            if k != i:
                fac = aug[k][i]
                for j in range(i, 5):
                    aug[k][j] -= fac * aug[i][j]
    return aug[0][4], aug[1][4], aug[2][4], aug[3][4]


def _replay(
    sess_list: List[Dict[str, Any]],
    mode: str,
    cache_weight: float,
    betas: Tuple[float, float, float, float],
    out_weight: float = 4.0,
) -> Dict[str, Any]:
    b0, b1, b2, b3 = betas

    def est_lat(ctx: int, fresh: int, out: int) -> float:
        return max(1.5, b0 + b1 * (ctx / 1e5) + b2 * (fresh / 1e5) + b3 * (out / 1e3))

    tot_prompt = tot_fresh = tot_cache = tot_out = 0
    tot_cost = tot_flops = tot_sec = 0.0
    extra_calls = over_200k = total_steps = 0
    peaks: List[int] = []

    for s in sess_list:
        steps = s["steps"]
        base_sys = min(steps[0]["ctx"], 35000)
        cur_ctx = base_sys
        eph_tok = core_tok = 0
        prev_real_ctx = steps[0]["ctx"]
        s_peak = 0

        for i, st in enumerate(steps):
            total_steps += 1
            real_ctx, real_inp, real_cache, real_out = st["ctx"], st["inp"], st["cache"], st["out"]

            if mode == "baseline":
                tot_prompt += real_ctx
                tot_fresh += real_inp
                tot_cache += real_cache
                tot_out += real_out
                tot_cost += real_inp + real_cache * cache_weight + real_out * out_weight
                tot_flops += real_inp * (1.0 + real_ctx / 2e5) + real_cache * (0.05 + real_ctx / 2e6) + real_out * out_weight
                tot_sec += est_lat(real_ctx, real_inp, real_out)
                s_peak = max(s_peak, real_ctx)
                if real_ctx >= 200000:
                    over_200k += 1
                continue

            if i == 0:
                delta = max(0, real_ctx - base_sys)
            else:
                d = real_ctx - prev_real_ctx
                delta = max(800, real_out + 1800) if (st["compaction"] or d < -30000) else max(400, d)
            prev_real_ctx = real_ctx

            if i > 0 and steps[i - 1]["tool_chars"] > 0:
                eph_r = min(0.85, (steps[i - 1]["eph_chars"] / steps[i - 1]["tool_chars"]) * 0.85 + 0.12)
            else:
                eph_r = 0.50

            real_miss_ratio = (real_inp / real_ctx) if st["ttl_miss"] else 0.0
            extra_step_sec = 0.0

            if mode == "tool_diet":
                kept = int(delta * (1.0 - 0.55 * eph_r))
                cur_ctx += kept
                if cur_ctx > 480000:
                    cur_ctx = 140000
                    fresh = cur_ctx
                elif i == 0 or st["ttl_miss"]:
                    fresh = max(kept, int(cur_ctx * max(0.85, real_miss_ratio)))
                else:
                    fresh = kept
                cache_rd = max(0, cur_ctx - fresh)

            elif mode == "hybrid_capsule":
                kept = int(delta * (1.0 - 0.55 * eph_r))
                if cur_ctx + kept > 160000:
                    extra_calls += 1
                    distill_out = 900
                    extra_step_sec += est_lat(cur_ctx, kept, distill_out)
                    tot_prompt += cur_ctx
                    tot_fresh += kept
                    tot_cache += max(0, cur_ctx - kept)
                    tot_out += distill_out
                    tot_cost += kept + max(0, cur_ctx - kept) * cache_weight + distill_out * out_weight
                    tot_flops += kept * (1.0 + cur_ctx / 2e5) + max(0, cur_ctx - kept) * (0.05 + cur_ctx / 2e6) + distill_out * out_weight
                    cur_ctx = base_sys + 18000 + kept
                    fresh = (18000 + kept) if not st["ttl_miss"] else cur_ctx
                    cache_rd = max(0, cur_ctx - fresh)
                else:
                    cur_ctx += kept
                    if i == 0 or st["ttl_miss"]:
                        fresh = max(kept, int(cur_ctx * max(0.85, real_miss_ratio)))
                    else:
                        fresh = kept
                    cache_rd = max(0, cur_ctx - fresh)

            else:  # clm_no_scr_freq | clm_no_scr_batch | clm_with_scr
                eph_tok += int(delta * eph_r)
                core_tok += delta - int(delta * eph_r)
                cur_ctx = base_sys + core_tok + eph_tok
                trigger = (
                    (mode == "clm_no_scr_freq" and i > 0 and i % 6 == 0 and eph_tok >= 12000)
                    or (mode == "clm_no_scr_batch" and eph_tok >= 85000)
                    or (mode == "clm_with_scr" and eph_tok >= 18000)
                )
                if trigger:
                    extra_calls += 1
                    edit_out = 400
                    extra_step_sec += est_lat(cur_ctx, delta, edit_out) + 0.5
                    tot_prompt += cur_ctx
                    tot_fresh += delta
                    tot_cache += max(0, cur_ctx - delta)
                    tot_out += edit_out
                    tot_cost += delta + max(0, cur_ctx - delta) * cache_weight + edit_out * out_weight
                    tot_flops += delta * (1.0 + cur_ctx / 2e5) + max(0, cur_ctx - delta) * (0.05 + cur_ctx / 2e6) + edit_out * out_weight

                    eph_tok = int(eph_tok * 0.15)
                    core_tok = int(core_tok * 0.72) + 700
                    cur_ctx = base_sys + core_tok + eph_tok
                    if mode == "clm_with_scr":
                        body = max(0, cur_ctx - base_sys)
                        fresh = cur_ctx if st["ttl_miss"] else (int(body * 0.25) + 700)
                    else:
                        fresh = cur_ctx if st["ttl_miss"] else max(0, cur_ctx - base_sys)
                    cache_rd = max(0, cur_ctx - fresh)
                else:
                    if i == 0 or st["ttl_miss"]:
                        fresh = max(delta, int(cur_ctx * max(0.85, real_miss_ratio)))
                    else:
                        fresh = delta
                    cache_rd = max(0, cur_ctx - fresh)

            tot_prompt += cur_ctx
            tot_fresh += fresh
            tot_cache += cache_rd
            tot_out += real_out
            tot_cost += fresh + cache_rd * cache_weight + real_out * out_weight
            tot_flops += fresh * (1.0 + cur_ctx / 2e5) + cache_rd * (0.05 + cur_ctx / 2e6) + real_out * out_weight
            tot_sec += est_lat(cur_ctx, fresh, real_out) + extra_step_sec
            s_peak = max(s_peak, cur_ctx)
            if cur_ctx >= 200000:
                over_200k += 1

        peaks.append(s_peak)

    return {
        "mode": mode,
        "prompt_M": tot_prompt / 1e6,
        "fresh_M": tot_fresh / 1e6,
        "cache_pct": tot_cache / max(1, tot_prompt) * 100.0,
        "cost_M": tot_cost / 1e6,
        "flops_M": tot_flops / 1e6,
        "hours": tot_sec / 3600.0,
        "avg_peak_k": statistics.mean(peaks) / 1000.0 if peaks else 0.0,
        "over_200k_pct": over_200k / max(1, total_steps) * 100.0,
        "extra_calls": extra_calls,
    }


def run(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ace_cli.py replay", description="Controlled replay on anonymized 195 coding traces.")
    ap.add_argument("--data", type=Path, default=_default_trace_path(), help="Path to anonymized_coding_traces_195.jsonl")
    ap.add_argument("--cache-weight", type=float, default=0.10, help="Cached input price multiplier (default: 0.10)")
    ap.add_argument("--out-weight", type=float, default=4.0, help="Output token price multiplier (default: 4.0)")
    args = ap.parse_args(argv)

    sessions: List[Dict[str, Any]] = []
    with args.data.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                sessions.append(json.loads(line))

    samples = [
        (st["ctx"], st["inp"], st["out"], st["lat"])
        for s in sessions
        for st in s["steps"]
        if st.get("lat") is not None
    ]
    ttl_misses = sum(1 for s in sessions for st in s["steps"] if st.get("ttl_miss"))
    total_steps = sum(len(s["steps"]) for s in sessions)
    betas = _fit_ols(samples)

    print(f"=== EMPIRICAL LATENCY OLS (n={len(samples)} real steps) ===")
    print(f"  step_sec = {betas[0]:.2f}s + {betas[1]:.2f}s*(ctx/100k) + {betas[2]:.2f}s*(fresh_inp/100k) + {betas[3]:.2f}s*(out/1k)")
    print(f"  Real TTL/cache-miss steps observed: {ttl_misses}/{total_steps} ({ttl_misses / max(1, total_steps) * 100:.2f}%)")

    modes = ["baseline", "clm_no_scr_freq", "clm_no_scr_batch", "tool_diet", "hybrid_capsule", "clm_with_scr"]
    slices = [
        (f"ALL {len(sessions)} CODING SESSIONS", sessions),
        ("36 MULTI-AGENT AUDIT SESSIONS", [s for s in sessions if s.get("is_multi_agent_audit")]),
        ("TOP 15 HEAVIEST SESSIONS", sorted(sessions, key=lambda s: sum(x["ctx"] for x in s["steps"]), reverse=True)[:15]),
    ]

    for label, subset in slices:
        if not subset:
            continue
        print(f"\n=== CONTROLLED REPLAY: {label} (cache_weight={args.cache_weight:.2f}) ===")
        b = _replay(subset, "baseline", args.cache_weight, betas, args.out_weight)
        for m in modes:
            r = _replay(subset, m, args.cache_weight, betas, args.out_weight)
            dc = (r["cost_M"] - b["cost_M"]) / b["cost_M"] * 100.0
            df = (r["flops_M"] - b["flops_M"]) / b["flops_M"] * 100.0
            dt = (r["hours"] - b["hours"]) / b["hours"] * 100.0
            dp = (r["prompt_M"] - b["prompt_M"]) / b["prompt_M"] * 100.0
            print(
                f"  {m:16s} | ctxSum={r['prompt_M']:6.1f}M({dp:+5.1f}%) | fresh={r['fresh_M']:5.1f}M "
                f"| cache={r['cache_pct']:4.1f}% | CostEq={r['cost_M']:5.1f}M({dc:+5.1f}%) "
                f"| FLOPs={r['flops_M']:5.1f}M({df:+5.1f}%) | Time={r['hours']:5.2f}h({dt:+5.1f}%) "
                f"| peak={r['avg_peak_k']:5.1f}k | edits={r['extra_calls']:4d}"
            )

    if abs(args.cache_weight - 0.25) > 1e-6:
        print(f"\n=== SENSITIVITY CHECK: ALL {len(sessions)} CODING SESSIONS (cache_weight=0.25) ===")
        b25 = _replay(sessions, "baseline", 0.25, betas, args.out_weight)
        for m in modes:
            r = _replay(sessions, m, 0.25, betas, args.out_weight)
            dc = (r["cost_M"] - b25["cost_M"]) / b25["cost_M"] * 100.0
            print(f"  {m:16s} | CostEq(0.25)={r['cost_M']:5.1f}M({dc:+5.1f}%) | fresh={r['fresh_M']:5.1f}M | Time={r['hours']:5.2f}h")
    return 0
