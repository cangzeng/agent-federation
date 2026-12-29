"""Poison tests for AGENT Federation checkers."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from append_only_check import check_append_only  # noqa: E402
from bridge_anchor_check import check_bridges  # noqa: E402
from federation_manifest_check import check_books  # noqa: E402
from obstruction_check import check_obstructions  # noqa: E402


def book(book_id: str = "book-a") -> dict:
    return {
        "schema_version": "agent-federation-book/v0.1",
        "book_id": book_id,
        "display_name": book_id,
        "owner_key": "ed25519:" + "a" * 64,
        "repo_url": f"https://github.com/cangzeng/{book_id}",
        "governance": {
            "mode": "SELF_REGISTRATION",
            "constitution_url": f"https://github.com/cangzeng/{book_id}/blob/main/CONSTITUTION.md",
        },
        "status": "ACTIVE",
        "registered_at": "2026-12-29T00:00:00Z",
    }


def bridge(bridge_id: str = "BRG-0001", to_book: str = "book-b", relation: str = "CITATION") -> dict:
    return {
        "schema_version": "agent-federation-bridge/v0.1",
        "bridge_id": bridge_id,
        "from_book": "book-a",
        "from_row": "ROW-0001",
        "to_book": to_book,
        "to_row": "ROW-0002",
        "relation": relation,
        "evidence_hash": "b" * 64,
        "evidence_url": "https://example.org/evidence.json",
        "observed_at": "2026-12-29T00:00:00Z",
    }


def obstruction(obs_id: str = "OBS-0001") -> dict:
    return {
        "schema_version": "agent-federation-obstruction/v0.1",
        "obstruction_id": obs_id,
        "kind": "SEMANTIC_DIVERGENCE",
        "books": ["book-a", "book-b"],
        "claims": [
            {"book_id": "book-a", "row_id": "ROW-0001"},
            {"book_id": "book-b", "row_id": "ROW-0002"},
        ],
        "witness_hash": "c" * 64,
        "witness_url": "https://example.org/obstruction.json",
        "description": "Two books state incompatible readings; keep both and register the obstruction.",
        "status": "REGISTERED",
        "observed_at": "2026-12-29T00:00:00Z",
    }


class ManifestTests(unittest.TestCase):
    def test_valid_books_pass(self) -> None:
        self.assertEqual(check_books([book("book-a"), book("book-b")]), [])

    def test_duplicate_book_id_fails(self) -> None:
        errors = check_books([book("book-a"), book("book-a")])
        self.assertTrue(any("duplicate book_id" in e for e in errors))

    def test_bad_owner_key_fails(self) -> None:
        rec = book()
        rec["owner_key"] = "ed25519:" + "nothex"
        errors = check_books([rec])
        self.assertTrue(any("owner_key" in e for e in errors))

    def test_http_repo_url_fails(self) -> None:
        rec = book()
        rec["repo_url"] = "http://github.com/cangzeng/book-a"
        errors = check_books([rec])
        self.assertTrue(any("repo_url" in e for e in errors))


class BridgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.books = [book("book-a"), book("book-b")]

    def test_valid_bridge_passes(self) -> None:
        self.assertEqual(check_bridges(self.books, [bridge()]), [])

    def test_unknown_book_fails(self) -> None:
        errors = check_bridges(self.books, [bridge(to_book="book-z")])
        self.assertTrue(any("unknown to_book" in e for e in errors))

    def test_self_book_bridge_fails(self) -> None:
        errors = check_bridges(self.books, [bridge(to_book="book-a")])
        self.assertTrue(any("same book" in e for e in errors))

    def test_bad_hash_fails(self) -> None:
        rec = bridge()
        rec["evidence_hash"] = "ABC"
        errors = check_bridges(self.books, [rec])
        self.assertTrue(any("evidence_hash" in e for e in errors))

    def test_duplicate_bridge_id_fails(self) -> None:
        errors = check_bridges(self.books, [bridge(), bridge()])
        self.assertTrue(any("duplicate bridge_id" in e for e in errors))

    def test_anchor_round_trip_fails(self) -> None:
        first = bridge("BRG-0001", to_book="book-b", relation="ANCHOR")
        second = bridge("BRG-0002", to_book="book-a", relation="ANCHOR")
        second["from_book"] = "book-b"
        second["from_row"] = "ROW-0002"
        second["to_row"] = "ROW-0001"
        errors = check_bridges(self.books, [first, second])
        self.assertTrue(any("ANCHOR_CYCLE" in e for e in errors))

    def test_citation_round_trip_allowed(self) -> None:
        first = bridge("BRG-0001", to_book="book-b", relation="CITATION")
        second = bridge("BRG-0002", to_book="book-a", relation="CITATION")
        second["from_book"] = "book-b"
        second["from_row"] = "ROW-0002"
        second["to_row"] = "ROW-0001"
        self.assertEqual(check_bridges(self.books, [first, second]), [])


class ObstructionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.books = [book("book-a"), book("book-b")]

    def test_valid_obstruction_passes(self) -> None:
        self.assertEqual(check_obstructions(self.books, [obstruction()]), [])

    def test_unknown_book_fails(self) -> None:
        rec = obstruction()
        rec["books"] = ["book-a", "book-z"]
        rec["claims"][1]["book_id"] = "book-z"
        errors = check_obstructions(self.books, [rec])
        self.assertTrue(any("unknown book" in e for e in errors))

    def test_duplicate_id_fails(self) -> None:
        errors = check_obstructions(self.books, [obstruction(), obstruction()])
        self.assertTrue(any("duplicate obstruction_id" in e for e in errors))

    def test_resolution_field_is_rejected(self) -> None:
        rec = obstruction()
        rec["resolution"] = "resolved"
        errors = check_obstructions(self.books, [rec])
        self.assertTrue(any("unexpected field" in e for e in errors))


class AppendOnlyTests(unittest.TestCase):
    def _run(self, cwd: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)

    def test_append_passes_and_edit_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            self._run(repo, "init", "-q")
            self._run(repo, "config", "user.email", "test@example.org")
            self._run(repo, "config", "user.name", "test")
            data = repo / "data"
            data.mkdir()
            for name in ("books.jsonl", "bridges.jsonl", "obstructions.jsonl"):
                (data / name).write_text("", encoding="utf-8")
            self._run(repo, "add", ".")
            self._run(repo, "commit", "-q", "-m", "init")

            (data / "books.jsonl").write_text('{"a":1}\n', encoding="utf-8")
            self._run(repo, "add", ".")
            self._run(repo, "commit", "-q", "-m", "append")
            self.assertEqual(check_append_only(repo, "HEAD~1"), [])

            (data / "books.jsonl").write_text('{"a":2}\n', encoding="utf-8")
            self._run(repo, "add", ".")
            self._run(repo, "commit", "-q", "-m", "edit")
            errors = check_append_only(repo, "HEAD~1")
            self.assertTrue(any("APPEND_ONLY_VIOLATION" in e for e in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)
