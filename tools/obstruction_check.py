#!/usr/bin/env python3
"""Validate data/obstructions.jsonl against the book registry."""

from __future__ import annotations

import argparse
import sys
from typing import Any

from common import BOOK_ID, HEX64, OBSTRUCTION_ID, HTTPS_URL, is_iso_datetime, load_jsonl, require_keys

REQUIRED = {
    "schema_version",
    "obstruction_id",
    "kind",
    "books",
    "claims",
    "witness_hash",
    "witness_url",
    "description",
    "status",
    "observed_at",
}
ALLOWED = REQUIRED
KINDS = {"SEMANTIC_DIVERGENCE", "GLUING_OBSTRUCTION"}


def check_obstructions(
    book_records: list[dict[str, Any]], obstruction_records: list[dict[str, Any]]
) -> list[str]:
    errors: list[str] = []
    registered_books = {r.get("book_id") for r in book_records if isinstance(r.get("book_id"), str)}
    seen_ids: set[str] = set()

    for index, rec in enumerate(obstruction_records, start=1):
        prefix = f"obstructions[{index}]"
        if not require_keys(rec, REQUIRED, ALLOWED, prefix, errors):
            continue
        if rec["schema_version"] != "agent-federation-obstruction/v0.1":
            errors.append(f"{prefix}: bad schema_version")
        obs_id = rec["obstruction_id"]
        if not isinstance(obs_id, str) or not OBSTRUCTION_ID.match(obs_id):
            errors.append(f"{prefix}: bad obstruction_id")
        elif obs_id in seen_ids:
            errors.append(f"{prefix}: duplicate obstruction_id {obs_id!r}")
        else:
            seen_ids.add(obs_id)
        if rec["kind"] not in KINDS:
            errors.append(f"{prefix}: bad kind")
        books = rec["books"]
        claims = rec["claims"]
        if not isinstance(books, list) or not (2 <= len(books) <= 3) or len(set(books)) != len(books):
            errors.append(f"{prefix}: books must be 2-3 unique book IDs")
            books = []
        for b in books:
            if not isinstance(b, str) or not BOOK_ID.match(b):
                errors.append(f"{prefix}: bad book id {b!r}")
            elif b not in registered_books:
                errors.append(f"{prefix}: unknown book {b!r}")
        if not isinstance(claims, list) or len(claims) != len(books):
            errors.append(f"{prefix}: claims must have one entry per book")
            claims = []
        claim_books: set[str] = set()
        for claim in claims:
            if not isinstance(claim, dict) or set(claim) != {"book_id", "row_id"}:
                errors.append(f"{prefix}: claim must have book_id and row_id only")
                continue
            if claim["book_id"] not in books:
                errors.append(f"{prefix}: claim book {claim['book_id']!r} not in books list")
            claim_books.add(claim["book_id"])
            if not isinstance(claim["row_id"], str) or not (1 <= len(claim["row_id"]) <= 120):
                errors.append(f"{prefix}: bad claim row_id")
        if books and claim_books != set(books):
            errors.append(f"{prefix}: claims must cover every listed book")
        if not isinstance(rec["witness_hash"], str) or not HEX64.match(rec["witness_hash"]):
            errors.append(f"{prefix}: witness_hash must be 64 lowercase hex chars")
        if not isinstance(rec["witness_url"], str) or not HTTPS_URL.match(rec["witness_url"]):
            errors.append(f"{prefix}: witness_url must be an https URL")
        if not isinstance(rec["description"], str) or not (1 <= len(rec["description"]) <= 2000):
            errors.append(f"{prefix}: description must be 1-2000 chars")
        if rec["status"] != "REGISTERED":
            errors.append(f"{prefix}: status must be REGISTERED (no resolution field)")
        if not is_iso_datetime(rec["observed_at"]):
            errors.append(f"{prefix}: observed_at must be ISO-8601 with timezone")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--books", default="data/books.jsonl")
    parser.add_argument("--obstructions", default="data/obstructions.jsonl")
    args = parser.parse_args()
    books, errors = load_jsonl(args.books)
    obstructions, obs_errors = load_jsonl(args.obstructions)
    errors.extend(obs_errors)
    errors.extend(check_obstructions(books, obstructions))
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(f"OK obstructions={len(obstructions)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
