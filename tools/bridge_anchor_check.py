#!/usr/bin/env python3
"""Validate data/bridges.jsonl against the book registry."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from common import BRIDGE_ID, HEX64, BOOK_ID, HTTPS_URL, is_iso_datetime, load_jsonl, require_keys

REQUIRED = {
    "schema_version",
    "bridge_id",
    "from_book",
    "from_row",
    "to_book",
    "to_row",
    "relation",
    "evidence_hash",
    "evidence_url",
    "observed_at",
}
ALLOWED = REQUIRED | {"z2_transition"}
RELATIONS = {"ANCHOR", "CITATION", "DISPUTES", "WITNESSES"}


def _anchor_cycles(edges: list[tuple[tuple[str, str], tuple[str, str]]]) -> list[str]:
    graph: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for src, dst in edges:
        graph.setdefault(src, []).append(dst)
    errors: list[str] = []
    state: dict[tuple[str, str], int] = {}
    stack: list[tuple[str, str]] = []

    def dfs(node: tuple[str, str]) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in graph.get(node, []):
            if state.get(nxt) == 0 or nxt not in state:
                dfs(nxt)
            elif state.get(nxt) == 1:
                try:
                    start = stack.index(nxt)
                except ValueError:
                    start = 0
                cycle = stack[start:] + [nxt]
                errors.append("ANCHOR_CYCLE: " + " -> ".join(f"{b}:{r}" for b, r in cycle))
        stack.pop()
        state[node] = 2

    for node in list(graph):
        if state.get(node, 0) == 0:
            dfs(node)
    return errors


def check_bridges(book_records: list[dict[str, Any]], bridge_records: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    book_ids = {r.get("book_id") for r in book_records if isinstance(r.get("book_id"), str)}
    seen_ids: set[str] = set()
    anchor_edges: list[tuple[tuple[str, str], tuple[str, str]]] = []

    for index, rec in enumerate(bridge_records, start=1):
        prefix = f"bridges[{index}]"
        if not require_keys(rec, REQUIRED, ALLOWED, prefix, errors):
            continue
        if rec["schema_version"] != "agent-federation-bridge/v0.1":
            errors.append(f"{prefix}: bad schema_version")
        bridge_id = rec["bridge_id"]
        if not isinstance(bridge_id, str) or not BRIDGE_ID.match(bridge_id):
            errors.append(f"{prefix}: bad bridge_id")
        elif bridge_id in seen_ids:
            errors.append(f"{prefix}: duplicate bridge_id {bridge_id!r}")
        else:
            seen_ids.add(bridge_id)
        for field in ("from_book", "to_book"):
            value = rec[field]
            if not isinstance(value, str) or not BOOK_ID.match(value):
                errors.append(f"{prefix}: bad {field}")
            elif value not in book_ids:
                errors.append(f"{prefix}: unknown {field} {value!r}")
        if rec["from_book"] == rec["to_book"]:
            errors.append(f"{prefix}: cross-book bridge cannot point to the same book")
        for field in ("from_row", "to_row"):
            value = rec[field]
            if not isinstance(value, str) or not (1 <= len(value) <= 120):
                errors.append(f"{prefix}: bad {field}")
        if rec["relation"] not in RELATIONS:
            errors.append(f"{prefix}: bad relation")
        if "z2_transition" in rec and (type(rec["z2_transition"]) is not int or rec["z2_transition"] not in (0, 1)):
            errors.append(f"{prefix}: z2_transition must be integer 0 or 1")
        if not isinstance(rec["evidence_hash"], str) or not HEX64.match(rec["evidence_hash"]):
            errors.append(f"{prefix}: evidence_hash must be 64 lowercase hex chars")
        if not isinstance(rec["evidence_url"], str) or not HTTPS_URL.match(rec["evidence_url"]):
            errors.append(f"{prefix}: evidence_url must be an https URL")
        if not is_iso_datetime(rec["observed_at"]):
            errors.append(f"{prefix}: observed_at must be ISO-8601 with timezone")
        if rec["relation"] == "ANCHOR":
            anchor_edges.append(((rec["from_book"], rec["from_row"]), (rec["to_book"], rec["to_row"])))

    errors.extend(_anchor_cycles(anchor_edges))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--books", default="data/books.jsonl")
    parser.add_argument("--bridges", default="data/bridges.jsonl")
    args = parser.parse_args()
    books, errors = load_jsonl(args.books)
    bridges, bridge_errors = load_jsonl(args.bridges)
    errors.extend(bridge_errors)
    errors.extend(check_bridges(books, bridges))
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(f"OK bridges={len(bridges)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
