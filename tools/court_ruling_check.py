#!/usr/bin/env python3
"""Cross-layer non-laundering checker for appended court rulings."""

from __future__ import annotations

import argparse
import re
import sys
from typing import Any

from common import HEX64, is_iso_datetime, load_jsonl, require_keys

RULING_ID = re.compile(r"^RUL-[0-9]{4}$")
CASE_ID = re.compile(r"^CASE-[A-Z0-9][A-Z0-9-]{3,40}$")
SHARD_ID = re.compile(r"^S-[0-9]{4}$")
SEAT_ID = re.compile(r"^SEAT-[0-9]{4}$")
REQUIRED = {
    "schema_version",
    "ruling_id",
    "case_id",
    "appeal_from",
    "decided_by",
    "decision",
    "lower_row_hash",
    "rewrites_lower_history",
    "appended_at",
}
ALLOWED = REQUIRED
DECISIONS = {"UPHOLD", "OVERTURN", "REMAND"}


def check_rulings(records: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    for idx, rec in enumerate(records, start=1):
        prefix = f"ruling[{idx}]"
        if not require_keys(rec, REQUIRED, ALLOWED, prefix, errors):
            continue
        if rec["schema_version"] != "agent-federation-court-ruling/v0.1":
            errors.append(f"{prefix}: bad schema_version")
        rid = rec["ruling_id"]
        if not isinstance(rid, str) or not RULING_ID.match(rid):
            errors.append(f"{prefix}: bad ruling_id")
        elif rid in seen_ids:
            errors.append(f"{prefix}: duplicate ruling_id")
        else:
            seen_ids.add(rid)
        if not isinstance(rec["case_id"], str) or not CASE_ID.match(rec["case_id"]):
            errors.append(f"{prefix}: bad case_id")
        if not isinstance(rec["appeal_from"], str) or not SHARD_ID.match(rec["appeal_from"]):
            errors.append(f"{prefix}: bad appeal_from shard")
        if not isinstance(rec["decided_by"], str) or not SEAT_ID.match(rec["decided_by"]):
            errors.append(f"{prefix}: bad decided_by seat")
        if rec["decision"] not in DECISIONS:
            errors.append(f"{prefix}: bad decision")
        if not isinstance(rec["lower_row_hash"], str) or not HEX64.match(rec["lower_row_hash"]):
            errors.append(f"{prefix}: lower_row_hash must be 64 lowercase hex")
        if rec["rewrites_lower_history"] is not False:
            errors.append(f"{prefix}: CROSS_LAYER_LAUNDERING upper ruling must not rewrite lower history")
        if not is_iso_datetime(rec["appended_at"]):
            errors.append(f"{prefix}: appended_at must be ISO-8601 with timezone")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rulings", default="court/rulings.jsonl")
    args = parser.parse_args()
    records, errors = load_jsonl(args.rulings)
    errors.extend(check_rulings(records))
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(f"OK court_rulings={len(records)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())