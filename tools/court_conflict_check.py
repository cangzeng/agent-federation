#!/usr/bin/env python3
"""Deterministic conflict checks for the dormant layered-registrar court.

Uses only the existing court v0.1 files and schemas:

* court/config.json       (routing salt / modulus)
* court/shards.jsonl      (routing_key -> shard_id)
* court/seats.jsonl       (seat_id / registrar_key / shard_id / heartbeat)
* court/rulings.jsonl     (append-only upper-layer ruling receipts)

Conflict classes over existing fields:

* DUPLICATE  - duplicate ruling_id, or multiple rulings for the same
               (case_id, lower_row_hash) with the same decision.
* CONTESTED  - multiple rulings for the same (case_id, lower_row_hash) with
               differing decisions; no side is selected.
* MISAPPLIED  - a ruling's decided_by seat is absent, not ACTIVE, or its
               heartbeat renew_by precedes the ruling's appended_at.

No schema fields are added.  The checker is shape/conflict evidence only.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from common import load_jsonl
from court_ruling_check import check_rulings
from court_seat_check import check_seats
from court_shard_check import check_shards


def _parse_dt(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _short_hash(value: Any) -> str:
    return value[:12] if isinstance(value, str) else "<missing>"


def check_conflicts(
    seats: list[dict[str, Any]],
    rulings: list[dict[str, Any]],
) -> list[str]:
    """Return deterministic DUPLICATE / CONTESTED / MISAPPLIED errors."""
    errors: list[str] = []

    # --- DUPLICATE ruling_id ------------------------------------------------
    id_counts: dict[str, int] = {}
    for rec in rulings:
        if not isinstance(rec, dict):
            continue
        rid = rec.get("ruling_id")
        if isinstance(rid, str) and rid:
            id_counts[rid] = id_counts.get(rid, 0) + 1
    for rid in sorted(id_counts):
        if id_counts[rid] > 1:
            errors.append(
                f"DUPLICATE ruling_id={rid} count={id_counts[rid]} "
                "reason=DUPLICATE_RULING_ID"
            )

    # --- DUPLICATE / CONTESTED per (case_id, lower_row_hash) ----------------
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for rec in rulings:
        if not isinstance(rec, dict):
            continue
        case_id = rec.get("case_id")
        lower_hash = rec.get("lower_row_hash")
        if isinstance(case_id, str) and isinstance(lower_hash, str):
            groups.setdefault((case_id, lower_hash), []).append(rec)

    for (case_id, lower_hash), group in sorted(groups.items()):
        if len(group) < 2:
            continue
        decisions = sorted(
            {
                rec.get("decision")
                for rec in group
                if isinstance(rec.get("decision"), str)
            }
        )
        ruling_ids = ",".join(
            str(rec.get("ruling_id", "?")) for rec in group
        )
        if len(decisions) > 1:
            errors.append(
                f"CONTESTED case_id={case_id} lower_row_hash={_short_hash(lower_hash)} "
                f"decisions={'|'.join(decisions)} rulings={ruling_ids}"
            )
        else:
            decision = decisions[0] if decisions else "<missing>"
            errors.append(
                f"DUPLICATE case_id={case_id} lower_row_hash={_short_hash(lower_hash)} "
                f"decision={decision} rulings={ruling_ids} "
                "reason=DUPLICATE_CASE_RULING"
            )

    # --- MISAPPLIED seat authority / heartbeat at ruling time ----------------
    seats_by_id: dict[str, dict[str, Any]] = {}
    for seat in seats:
        if isinstance(seat, dict) and isinstance(seat.get("seat_id"), str):
            seats_by_id[seat["seat_id"]] = seat

    for rec in rulings:
        if not isinstance(rec, dict):
            continue
        rid = rec.get("ruling_id", "?")
        seat_id = rec.get("decided_by")
        seat = seats_by_id.get(seat_id) if isinstance(seat_id, str) else None
        if seat is None:
            errors.append(
                f"MISAPPLIED ruling_id={rid} decided_by={seat_id} "
                "reason=SEAT_NOT_FOUND"
            )
            continue
        status = seat.get("status")
        if status != "ACTIVE":
            errors.append(
                f"MISAPPLIED ruling_id={rid} decided_by={seat_id} "
                f"reason=SEAT_NOT_ACTIVE status={status}"
            )
            continue
        renew_by = _parse_dt(seat.get("renew_by"))
        appended_at = _parse_dt(rec.get("appended_at"))
        if renew_by is None or appended_at is None:
            errors.append(
                f"MISAPPLIED ruling_id={rid} decided_by={seat_id} "
                "reason=HEARTBEAT_OR_TIME_INVALID"
            )
        elif renew_by < appended_at:
            errors.append(
                f"MISAPPLIED ruling_id={rid} decided_by={seat_id} "
                f"reason=HEARTBEAT_EXPIRED renew_by={seat.get('renew_by')} "
                f"appended_at={rec.get('appended_at')}"
            )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="court/config.json")
    parser.add_argument("--shards", default="court/shards.jsonl")
    parser.add_argument("--seats", default="court/seats.jsonl")
    parser.add_argument("--rulings", default="court/rulings.jsonl")
    args = parser.parse_args()

    errors: list[str] = []

    try:
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL config: {exc}")
        return 1

    shards, shard_load_errors = load_jsonl(args.shards)
    seats, seat_load_errors = load_jsonl(args.seats)
    rulings, ruling_load_errors = load_jsonl(args.rulings)
    errors.extend(shard_load_errors)
    errors.extend(seat_load_errors)
    errors.extend(ruling_load_errors)

    errors.extend(check_shards(shards, config))
    errors.extend(check_seats(seats, as_of=datetime.now(timezone.utc)))
    errors.extend(check_rulings(rulings))
    conflict_errors = check_conflicts(seats, rulings)
    errors.extend(conflict_errors)

    if errors:
        for err in errors:
            print(f"FAIL {err}")
        print(
            f"FAIL court_conflict conflicts={len(conflict_errors)} "
            f"total_errors={len(errors)} seats={len(seats)} rulings={len(rulings)}"
        )
        return 1
    print(
        f"PASS court_conflict conflicts=0 "
        f"seats={len(seats)} rulings={len(rulings)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
