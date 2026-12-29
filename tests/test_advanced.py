"""Tests for gluing, Sybil advisory watch, and court scaffold."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from court_ruling_check import check_rulings  # noqa: E402
from court_seat_check import check_seats  # noqa: E402
from gluing_check import check_gluing  # noqa: E402
from sybil_cluster_watch import find_clusters  # noqa: E402


def book(book_id: str, owner: str | None = None) -> dict:
    return {
        "schema_version": "agent-federation-book/v0.1",
        "book_id": book_id,
        "owner_key": "ed25519:" + (owner or ("a" * 64)),
        "repo_url": f"https://github.com/cangzeng/{book_id}",
        "governance": {
            "mode": "SELF_REGISTRATION",
            "constitution_url": f"https://github.com/cangzeng/{book_id}/blob/main/CONSTITUTION.md",
        },
        "status": "ACTIVE",
        "registered_at": "2026-12-29T00:00:00Z",
    }


def bridge(
    bid: str,
    a: str,
    ar: str,
    b: str,
    br: str,
    relation: str = "CITATION",
    z2_transition: int | None = 0,
) -> dict:
    rec = {
        "schema_version": "agent-federation-bridge/v0.1",
        "bridge_id": bid,
        "from_book": a,
        "from_row": ar,
        "to_book": b,
        "to_row": br,
        "relation": relation,
        "evidence_hash": "b" * 64,
        "evidence_url": "https://example.org/evidence.json",
        "observed_at": "2026-12-29T00:00:00Z",
    }
    if z2_transition is not None:
        rec["z2_transition"] = z2_transition
    return rec


def gluing_obs(obs_id: str = "OBS-0001") -> dict:
    return {
        "schema_version": "agent-federation-obstruction/v0.1",
        "obstruction_id": obs_id,
        "kind": "GLUING_OBSTRUCTION",
        "books": ["book-a", "book-b", "book-c"],
        "claims": [
            {"book_id": "book-a", "row_id": "R1"},
            {"book_id": "book-b", "row_id": "R2"},
            {"book_id": "book-c", "row_id": "R3"},
        ],
        "witness_hash": "c" * 64,
        "witness_url": "https://example.org/obstruction.json",
        "description": "Triple disagreement witness.",
        "status": "REGISTERED",
        "observed_at": "2026-12-29T00:00:00Z",
    }


class GluingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.books = [book("book-a"), book("book-b"), book("book-c")]
        self.bridges = [
            bridge("BRG-0001", "book-a", "R1", "book-b", "R2", z2_transition=1),
            bridge("BRG-0002", "book-b", "R2", "book-c", "R3", z2_transition=0),
            bridge("BRG-0003", "book-a", "R1", "book-c", "R3", z2_transition=0),
        ]

    def test_nonzero_cech_class_acknowledged(self) -> None:
        # 1 + 0 + 0 = 1 mod 2 -> nonzero class in H^1 of the triple cover
        errors, ack = check_gluing(self.books, self.bridges, [gluing_obs()])
        self.assertEqual(errors, [])
        self.assertEqual(ack, ["OBS-0001"])

    def test_trivial_coboundary_rejected(self) -> None:
        # all-zero transitions -> coboundary 0 -> no obstruction class
        bridges = [
            bridge("BRG-0001", "book-a", "R1", "book-b", "R2", z2_transition=0),
            bridge("BRG-0002", "book-b", "R2", "book-c", "R3", z2_transition=0),
            bridge("BRG-0003", "book-a", "R1", "book-c", "R3", z2_transition=0),
        ]
        errors, ack = check_gluing(self.books, bridges, [gluing_obs()])
        self.assertTrue(any("GLUING_CLASS_TRIVIAL_COBOUNDARY" in e for e in errors))
        self.assertEqual(ack, [])

    def test_missing_edge_fails(self) -> None:
        errors, ack = check_gluing(self.books, self.bridges[:2], [gluing_obs()])
        self.assertTrue(any("MISSING_GLUING_WITNESS" in e for e in errors))
        self.assertEqual(ack, [])

    def test_missing_transition_fails(self) -> None:
        bridges = [
            bridge("BRG-0001", "book-a", "R1", "book-b", "R2", z2_transition=None),
            *self.bridges[1:],
        ]
        errors, _ = check_gluing(self.books, bridges, [gluing_obs()])
        self.assertTrue(any("MISSING_Z2_TRANSITION" in e for e in errors))

    def test_two_book_gluing_fails(self) -> None:
        obs = gluing_obs()
        obs["books"] = ["book-a", "book-b"]
        obs["claims"] = obs["claims"][:2]
        errors, _ = check_gluing(self.books, self.bridges[:1], [obs])
        self.assertTrue(any("GLUING_REQUIRES_THREE_BOOKS" in e for e in errors))


class SybilWatchTests(unittest.TestCase):
    def test_dense_triangle_is_advisory(self) -> None:
        books = [book("book-a"), book("book-b"), book("book-c")]
        bridges = [
            bridge("BRG-0001", "book-a", "R1", "book-b", "R2"),
            bridge("BRG-0002", "book-b", "R2", "book-c", "R3"),
            bridge("BRG-0003", "book-a", "R1", "book-c", "R3"),
        ]
        warnings = find_clusters(books, bridges)
        self.assertTrue(any(w["kind"] == "DENSE_BRIDGE_CLUSTER" for w in warnings))
        self.assertTrue(all(w["status"] == "ADVISORY_UNMEASURED" for w in warnings))

    def test_shared_owner_key_is_advisory(self) -> None:
        books = [book("book-a", "d" * 64), book("book-b", "d" * 64)]
        warnings = find_clusters(books, [])
        self.assertTrue(any(w["kind"] == "SHARED_OWNER_KEY" for w in warnings))


class CourtScaffoldTests(unittest.TestCase):
    def seat(self) -> dict:
        return {
            "schema_version": "agent-federation-court-seat/v0.1",
            "seat_id": "SEAT-0001",
            "registrar_key": "ed25519:" + "e" * 64,
            "shard_id": "S-0001",
            "status": "ACTIVE",
            "last_heartbeat": "2026-12-28T00:00:00Z",
            "renew_by": "2026-12-31T00:00:00Z",
        }

    def ruling(self) -> dict:
        return {
            "schema_version": "agent-federation-court-ruling/v0.1",
            "ruling_id": "RUL-0001",
            "case_id": "CASE-0001",
            "appeal_from": "S-0001",
            "decided_by": "SEAT-0001",
            "decision": "UPHOLD",
            "lower_row_hash": "f" * 64,
            "rewrites_lower_history": False,
            "appended_at": "2026-12-29T00:00:00Z",
        }

    def test_seat_valid_and_expired(self) -> None:
        as_of = datetime(2026, 12, 29, tzinfo=timezone.utc)
        self.assertEqual(check_seats([self.seat()], as_of=as_of), [])
        expired = self.seat()
        expired["renew_by"] = "2026-12-28T12:00:00Z"
        errors = check_seats([expired], as_of=as_of)
        self.assertTrue(any("SEAT_HEARTBEAT_EXPIRED" in e for e in errors))

    def test_ruling_non_laundering(self) -> None:
        self.assertEqual(check_rulings([self.ruling()]), [])
        bad = self.ruling()
        bad["rewrites_lower_history"] = True
        errors = check_rulings([bad])
        self.assertTrue(any("CROSS_LAYER_LAUNDERING" in e for e in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)