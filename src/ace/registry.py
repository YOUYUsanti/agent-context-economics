"""Vertical-slice action registry for ACE."""
from __future__ import annotations

from typing import Callable, Dict, List, Tuple

from ace.features.audit import run as run_audit
from ace.features.breakeven import run as run_breakeven
from ace.features.privacy import run as run_privacy
from ace.features.replay import run as run_replay

Handler = Callable[[List[str]], int]

_ACTIONS: List[Tuple[str, str, Handler]] = [
    ("replay", "Reproduce 195-session CLM vs Tool-Diet vs 160K-Capsule controlled replay", run_replay),
    ("breakeven", "Analyze 95 side-asks + 63 cross-turn transitions & compute break-even curves", run_breakeven),
    ("audit", "Audit your own local JSONL coding-agent logs offline for bloat & cache misses", run_audit),
    ("privacy", "Run strict zero-PII / zero-path / zero-secret pre-publish gate scan", run_privacy),
]


def get_handlers() -> Dict[str, Handler]:
    return {name: fn for name, _, fn in _ACTIONS}


def list_actions() -> List[Tuple[str, str]]:
    return [(name, desc) for name, desc, _ in _ACTIONS]
