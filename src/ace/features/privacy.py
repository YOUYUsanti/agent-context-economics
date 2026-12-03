"""Strict pre-publish zero-PII / zero-path / zero-secret scanner."""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import List, Tuple

FORBIDDEN_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("windows_user_path", re.compile(r"[A-Za-z]:\\Users\\[^\\\s\"'`]+", re.IGNORECASE)),
    ("windows_fwd_user_path", re.compile(r"[A-Za-z]:/Users/[^/\s\"'`]+", re.IGNORECASE)),
    ("unix_home_path", re.compile(r"(?:/Users/|/home/)[A-Za-z0-9._-]+")),
    ("uuid_v4", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE)),
    ("openai_or_anthropic_key", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,})\b")),
    ("email_address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
]

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}
SKIP_FILES = {".privacy_blocklist.local.txt"}
TEXT_SUFFIXES = {".md", ".py", ".json", ".jsonl", ".csv", ".txt", ".ps1", ".sh", ".cff", ".yml", ".yaml", ".toml"}


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _load_local_blocklist(root: Path) -> List[Tuple[str, re.Pattern[str]]]:
    bl = root / ".privacy_blocklist.local.txt"
    extra: List[Tuple[str, re.Pattern[str]]] = []
    if bl.is_file():
        for raw in bl.read_text(encoding="utf-8", errors="ignore").splitlines():
            term = raw.strip()
            if term and not term.startswith("#"):
                extra.append((f"local_blocklist:{term[:16]}", re.compile(re.escape(term), re.IGNORECASE)))
    return extra


def scan_repo(root: Path, include_self: bool = False) -> List[Tuple[str, int, str, str]]:
    findings: List[Tuple[str, int, str, str]] = []
    self_path = Path(__file__).resolve()
    patterns = FORBIDDEN_PATTERNS + _load_local_blocklist(root)

    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts) or p.name in SKIP_FILES:
            continue
        if not include_self and p.resolve() == self_path:
            continue
        if p.suffix.lower() not in TEXT_SUFFIXES and p.name not in ("LICENSE", ".gitignore"):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        rel = p.relative_to(root).as_posix()
        for line_no, line in enumerate(text.splitlines(), 1):
            for rule_name, rx in patterns:
                m = rx.search(line)
                if m:
                    findings.append((rel, line_no, rule_name, m.group(0)[:60]))
    return findings


def run(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(prog="ace_cli.py privacy", description="Zero-PII pre-publish gate scanner.")
    ap.add_argument("--root", type=Path, default=_default_repo_root(), help="Repository root to scan")
    args = ap.parse_args(argv)

    findings = scan_repo(args.root)
    if findings:
        print(f"[FAIL] Privacy gate detected {len(findings)} potential leak(s):")
        for rel, line_no, rule, snippet in findings[:30]:
            print(f"  - {rel}:{line_no} [{rule}] -> {snippet!r}")
        return 1
    print(f"[PASS] Zero-PII privacy gate clean across {args.root.name} (0 user paths, 0 UUIDs, 0 keys, 0 emails, 0 private terms).")
    return 0
