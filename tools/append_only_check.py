#!/usr/bin/env python3
"""Fail if any append-only federation data file loses or edits an existing line."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

DEFAULT_PATHS = ("data/books.jsonl", "data/bridges.jsonl", "data/obstructions.jsonl")


def check_append_only(repo: str | Path, base: str | None = None) -> list[str]:
    if base and set(base.strip()) == {"0"}:
        return []
    cmd = ["git", "-C", str(repo), "diff", "--unified=0", "--no-color"]
    if base:
        cmd += [base, "HEAD"]
    cmd += ["--", *DEFAULT_PATHS]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout).strip()
        return [f"GIT_DIFF_FAILED: {msg}"]
    removed = [
        line
        for line in proc.stdout.splitlines()
        if line.startswith("-") and not line.startswith("---")
    ]
    if removed:
        return [
            f"APPEND_ONLY_VIOLATION: {len(removed)} removed/edited line(s) in data/*.jsonl"
        ]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", default=None)
    args = parser.parse_args()
    errors = check_append_only(args.repo, args.base)
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print("OK append-only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
