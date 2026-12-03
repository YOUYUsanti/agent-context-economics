"""Core dispatcher for Agent Context Economics (ACE) CLI."""
from __future__ import annotations

from pathlib import Path
from typing import Sequence

from ace.registry import get_handlers, list_actions

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"


def dispatch(argv: Sequence[str]) -> int:
    handlers = get_handlers()
    if not argv or argv[0] in ("-h", "--help"):
        print("Usage: python ace_cli.py <action> [options]")
        print("Actions:")
        for name, desc in list_actions():
            print(f"  {name:12s} {desc}")
        return 0
    action = argv[0]
    if action not in handlers:
        print(f"Unknown action: {action}. Run with --help to list actions.")
        return 2
    return int(handlers[action](list(argv[1:])) or 0)
