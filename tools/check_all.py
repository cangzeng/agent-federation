#!/usr/bin/env python3
"""Run all AGENT Federation shape and reference checks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bridge_anchor_check import check_bridges  # noqa: E402
from common import load_jsonl  # noqa: E402
from federation_manifest_check import check_books  # noqa: E402
from obstruction_check import check_obstructions  # noqa: E402


def main() -> int:
    errors: list[str] = []
    for schema in sorted((ROOT / "schema").glob("*.json")):
        try:
            json.loads(schema.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{schema.name}: invalid JSON: {exc}")
    books, errs = load_jsonl(ROOT / "data" / "books.jsonl")
    errors.extend(errs)
    errors.extend(check_books(books))
    bridges, errs = load_jsonl(ROOT / "data" / "bridges.jsonl")
    errors.extend(errs)
    errors.extend(check_bridges(books, bridges))
    obstructions, errs = load_jsonl(ROOT / "data" / "obstructions.jsonl")
    errors.extend(errs)
    errors.extend(check_obstructions(books, obstructions))
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(
        "OK "
        f"books={len(books)} bridges={len(bridges)} obstructions={len(obstructions)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
