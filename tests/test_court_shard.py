"""Tests for deterministic court shard routing."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from court_shard_check import check_shards, route_shard  # noqa: E402

CONFIG = {
    "schema_version": "agent-federation-court/v0.1",
    "status": "DORMANT",
    "routing_salt": "agent-federation-court-shard/v0.1",
    "routing_modulus": 10000,
}


def shard_record(key: str = "qing-claims", shard_id: str | None = None) -> dict:
    return {
        "schema_version": "agent-federation-court-shard/v0.1",
        "shard_id": shard_id or route_shard(key, CONFIG["routing_salt"], CONFIG["routing_modulus"]),
        "routing_key": key,
        "assigned_at": "2026-12-29T00:00:00Z",
        "status": "ASSIGNED",
    }


class CourtShardTests(unittest.TestCase):
    def test_route_is_deterministic(self) -> None:
        first = route_shard("qing-claims", CONFIG["routing_salt"], CONFIG["routing_modulus"])
        second = route_shard("qing-claims", CONFIG["routing_salt"], CONFIG["routing_modulus"])
        self.assertEqual(first, second)
        self.assertRegex(first, r"^S-[0-9]{4}$")
        self.assertEqual(first, "S-9408")

    def test_valid_record(self) -> None:
        self.assertEqual(check_shards([shard_record()], CONFIG), [])

    def test_tampered_shard_rejected(self) -> None:
        bad = shard_record(shard_id="S-0000")
        errors = check_shards([bad], CONFIG)
        self.assertTrue(any("SHARD_ROUTE_MISMATCH" in e for e in errors))

    def test_duplicate_key_rejected(self) -> None:
        rec = shard_record()
        dup = dict(rec, shard_id="S-0001")
        errors = check_shards([rec, dup], CONFIG)
        self.assertTrue(any("duplicate routing_key" in e for e in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)