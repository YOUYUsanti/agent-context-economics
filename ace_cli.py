#!/usr/bin/env python3
"""Top-level CLI entry for Agent Context Economics (ACE)."""
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ace.core import dispatch  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(dispatch(sys.argv[1:]))
