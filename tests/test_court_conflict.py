"""Tests for dormant court conflict checks (no new schema fields)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from court_conflict_check import check_conflicts  # noqa: E402


def seat(
    seat_id: str = "SEAT-0001",
    *,
    status: str = "ACTIVE",
    renew_by: str = "2026-12-31T00:00:00Z",
) -> dict:
    return {
        "schema_version": "agent-federation-court-seat/v0.1",
        "seat_id": seat_id,
        "registrar_key": "ed25519:" + "e" * 64,
        "shard_id": "S-0001",
        "status": status,
        "last_heartbeat": "2026-12-28T00:00:00Z",
        "renew_by": renew_by,
    }


def ruling(
    ruling_id: str = "RUL-0001",
    *,
    case_id: str = "CASE-0001",
    lower_hash: str = "f" * 64,
    decided_by: str = "SEAT-0001",
    decision: str = "UPHOLD",
    appended_at: str = "2026-12-29T00:00:00Z",
) -> dict:
    return {
        "schema_version": "agent-federation-court-ruling/v0.1",
        "ruling_id": ruling_id,
        "case_id": case_id,
        "appeal_from": "S-0001",
        "decided_by": decided_by,
        "decision": decision,
        "lower_row_hash": lower_hash,
        "rewrites_lower_history": False,
        "appended_at": appended_at,
    }


class CourtConflictTests(unittest.TestCase):
    def test_empty_court_passes(self) -> None:
        self.assertEqual(check_conflicts([], []), [])

    def test_valid_ruling_passes(self) -> None:
        self.assertEqual(check_conflicts([seat()], [ruling()]), [])

    def test_duplicate_ruling_id_is_duplicate(self) -> None:
        first = ruling()
        second = ruling(case_id="CASE-0002", lower_hash="a" * 64)
        errors = check_conflicts([seat()], [first, second])
        self.assertTrue(any(e.startswith("DUPLICATE") and "RUL-0001" in e for e in errors))

    def test_same_case_lower_hash_same_decision_is_duplicate(self) -> None:
        first = ruling("RUL-0001")
        second = ruling("RUL-0002", decided_by="SEAT-0001")
        errors = check_conflicts([seat()], [first, second])
        self.assertTrue(any(e.startswith("DUPLICATE") and "DUPLICATE_CASE_RULING" in e for e in errors))
        self.assertFalse(any(e.startswith("CONTESTED") for e in errors))

    def test_conflicting_decisions_are_contested(self) -> None:
        first = ruling("RUL-0001", decision="UPHOLD")
        second = ruling("RUL-0002", decision="OVERTURN")
        errors = check_conflicts([seat()], [first, second])
        self.assertTrue(any(
            e.startswith("CONTESTED") and "OVERTURN" in e and "UPHOLD" in e
            for e in errors
        ))
        self.assertFalse(any(e.startswith("DUPLICATE") for e in errors))

    def test_missing_seat_is_misapplied(self) -> None:
        errors = check_conflicts([], [ruling(decided_by="SEAT-9999")])
        self.assertTrue(any(e.startswith("MISAPPLIED") and "SEAT_NOT_FOUND" in e for e in errors))

    def test_suspended_seat_is_misapplied(self) -> None:
        errors = check_conflicts([seat(status="SUSPENDED")], [ruling()])
        self.assertTrue(any(e.startswith("MISAPPLIED") and "SEAT_NOT_ACTIVE" in e for e in errors))

    def test_expired_heartbeat_at_ruling_time_is_misapplied(self) -> None:
        errors = check_conflicts(
            [seat(renew_by="2026-12-28T12:00:00Z")],
            [ruling(appended_at="2026-12-29T00:00:00Z")],
        )
        self.assertTrue(any(e.startswith("MISAPPLIED") and "HEARTBEAT_EXPIRED" in e for e in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)