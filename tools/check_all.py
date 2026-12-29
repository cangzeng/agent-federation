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
from court_conflict_check import check_conflicts  # noqa: E402
from court_ruling_check import check_rulings  # noqa: E402
from court_seat_check import check_seats  # noqa: E402
from court_shard_check import check_shards  # noqa: E402
from federation_manifest_check import check_books  # noqa: E402
from gluing_check import check_gluing  # noqa: E402
from sybil_cluster_watch import find_clusters  # noqa: E402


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
    gluing_errors, acknowledged = check_gluing(books, bridges, obstructions)
    errors.extend(gluing_errors)
    seats, errs = load_jsonl(ROOT / "court" / "seats.jsonl")
    errors.extend(errs)
    errors.extend(check_seats(seats))
    rulings, errs = load_jsonl(ROOT / "court" / "rulings.jsonl")
    errors.extend(errs)
    errors.extend(check_rulings(rulings))
    errors.extend(check_conflicts(seats, rulings))
    config = json.loads((ROOT / "court" / "config.json").read_text(encoding="utf-8"))
    shards, errs = load_jsonl(ROOT / "court" / "shards.jsonl")
    errors.extend(errs)
    errors.extend(check_shards(shards, config))
    sybil_warnings = find_clusters(books, bridges)
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(
        "OK "
        f"books={len(books)} bridges={len(bridges)} obstructions={len(obstructions)} "
        f"gluing_ack={len(acknowledged)} seats={len(seats)} shards={len(shards)} rulings={len(rulings)} "
        f"sybil_advisory={len(sybil_warnings)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
