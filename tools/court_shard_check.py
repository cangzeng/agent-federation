#!/usr/bin/env python3
"""Deterministic shard router and registry check for the dormant court.

Routing is a pure function of (routing_salt, routing_key):

    bucket = int(sha256(f"{salt}\\0{key}").hexdigest()[:16], 16) % modulus
    shard_id = f"S-{bucket:04d}"

The salt and modulus live in court/config.json and may be revised by an
explicit amendment.  This is a deterministic content-addressed bucket, not a
claim about how many registrars will ever be seated.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from common import is_iso_datetime, load_jsonl, require_keys

SHARD_ID = "S-[0-9]{4}"
REQUIRED = {"schema_version", "shard_id", "routing_key", "assigned_at", "status"}
ALLOWED = REQUIRED
STATUSES = {"ASSIGNED", "FROZEN"}


def route_shard(routing_key: str, salt: str, modulus: int = 10000) -> str:
    if not isinstance(routing_key, str) or not routing_key.strip():
        raise ValueError("routing_key must be a non-empty string")
    if modulus < 1 or modulus > 10000:
        raise ValueError("modulus must be in 1..10000")
    digest = hashlib.sha256(f"{salt}\0{routing_key}".encode("utf-8")).hexdigest()
    bucket = int(digest[:16], 16) % modulus
    return f"S-{bucket:04d}"


def check_shards(records: list[dict[str, Any]], config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    salt = config.get("routing_salt")
    modulus = config.get("routing_modulus")
    if not isinstance(salt, str) or not salt:
        errors.append("config: routing_salt must be a non-empty string")
        return errors
    if type(modulus) is not int or not (1 <= modulus <= 10000):
        errors.append("config: routing_modulus must be integer 1..10000")
        return errors
    seen_shards: set[str] = set()
    seen_keys: set[str] = set()
    for idx, rec in enumerate(records, start=1):
        prefix = f"shard[{idx}]"
        if not require_keys(rec, REQUIRED, ALLOWED, prefix, errors):
            continue
        if rec["schema_version"] != "agent-federation-court-shard/v0.1":
            errors.append(f"{prefix}: bad schema_version")
        sid = rec["shard_id"]
        key = rec["routing_key"]
        if not isinstance(sid, str) or not re.fullmatch(SHARD_ID, sid):
            errors.append(f"{prefix}: bad shard_id")
        if not isinstance(key, str) or not key.strip():
            errors.append(f"{prefix}: bad routing_key")
        if rec["status"] not in STATUSES:
            errors.append(f"{prefix}: bad status")
        if not is_iso_datetime(rec["assigned_at"]):
            errors.append(f"{prefix}: assigned_at must be ISO-8601 with timezone")
        if not isinstance(sid, str) or not isinstance(key, str):
            continue
        if sid in seen_shards:
            errors.append(f"{prefix}: duplicate shard_id {sid}")
        else:
            seen_shards.add(sid)
        if key in seen_keys:
            errors.append(f"{prefix}: duplicate routing_key {key}")
        else:
            seen_keys.add(key)
        expected = route_shard(key, salt, modulus)
        if sid != expected:
            errors.append(f"{prefix}: SHARD_ROUTE_MISMATCH key={key} expected={expected} got={sid}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="court/config.json")
    parser.add_argument("--shards", default="court/shards.jsonl")
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    records, errors = load_jsonl(args.shards)
    errors.extend(check_shards(records, config))
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(f"OK shards={len(records)} salt={config['routing_salt']} modulus={config['routing_modulus']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())