#!/usr/bin/env python3
"""Dormant layered-registrar seat/heartbeat check."""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from typing import Any

from common import is_iso_datetime, load_jsonl, require_keys

SEAT_ID = re.compile(r"^SEAT-[0-9]{4}$")
SHARD_ID = re.compile(r"^S-[0-9]{4}$")
REGISTRAR_KEY = re.compile(r"^(ed25519|sha256):[0-9a-f]{64}$")
REQUIRED = {"schema_version", "seat_id", "registrar_key", "shard_id", "status", "last_heartbeat", "renew_by"}
ALLOWED = REQUIRED
STATUSES = {"ACTIVE", "SUSPENDED", "RETIRED"}


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def check_seats(records: list[dict[str, Any]], *, as_of: datetime | None = None) -> list[str]:
    errors: list[str] = []
    as_of = as_of or datetime.now(timezone.utc)
    seen_seats: set[str] = set()
    seen_keys: set[str] = set()
    for idx, rec in enumerate(records, start=1):
        prefix = f"seat[{idx}]"
        if not require_keys(rec, REQUIRED, ALLOWED, prefix, errors):
            continue
        if rec["schema_version"] != "agent-federation-court-seat/v0.1":
            errors.append(f"{prefix}: bad schema_version")
        seat_id = rec["seat_id"]
        if not isinstance(seat_id, str) or not SEAT_ID.match(seat_id):
            errors.append(f"{prefix}: bad seat_id")
        elif seat_id in seen_seats:
            errors.append(f"{prefix}: duplicate seat_id")
        else:
            seen_seats.add(seat_id)
        key = rec["registrar_key"]
        if not isinstance(key, str) or not REGISTRAR_KEY.match(key):
            errors.append(f"{prefix}: bad registrar_key")
        elif key in seen_keys:
            errors.append(f"{prefix}: duplicate registrar_key across seats")
        else:
            seen_keys.add(key)
        if not isinstance(rec["shard_id"], str) or not SHARD_ID.match(rec["shard_id"]):
            errors.append(f"{prefix}: bad shard_id")
        if rec["status"] not in STATUSES:
            errors.append(f"{prefix}: bad status")
        if not is_iso_datetime(rec["last_heartbeat"]) or not is_iso_datetime(rec["renew_by"]):
            errors.append(f"{prefix}: heartbeat timestamps must be ISO-8601 with timezone")
            continue
        if _dt(rec["renew_by"]) < _dt(rec["last_heartbeat"]):
            errors.append(f"{prefix}: renew_by precedes last_heartbeat")
        if rec["status"] == "ACTIVE" and _dt(rec["renew_by"]) < as_of:
            errors.append(f"{prefix}: SEAT_HEARTBEAT_EXPIRED renew_by={rec['renew_by']}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seats", default="court/seats.jsonl")
    args = parser.parse_args()
    records, errors = load_jsonl(args.seats)
    errors.extend(check_seats(records))
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(f"OK seats={len(records)} dormant={sum(1 for r in records if r.get('status') != 'ACTIVE')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())