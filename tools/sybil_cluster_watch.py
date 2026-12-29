#!/usr/bin/env python3
"""Advisory Sybil-cluster watch (UNMEASURED under n<10).

Heuristics: dense cross-book bridge components and books sharing an owner key.
The output is advisory only and never changes book status or credit.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from typing import Any

from common import load_jsonl


def find_clusters(
    books: list[dict[str, Any]],
    bridges: list[dict[str, Any]],
    *,
    min_size: int = 3,
    density_threshold: float = 0.67,
) -> list[dict[str, Any]]:
    book_ids = {b.get("book_id") for b in books if isinstance(b.get("book_id"), str)}
    owners: dict[str, list[str]] = defaultdict(list)
    for b in books:
        if isinstance(b.get("book_id"), str) and isinstance(b.get("owner_key"), str):
            owners[b["owner_key"]].append(b["book_id"])

    edges: set[tuple[str, str]] = set()
    for br in bridges:
        if br.get("relation") not in {"ANCHOR", "CITATION", "DISPUTES", "WITNESSES"}:
            continue
        a, b = br.get("from_book"), br.get("to_book")
        if a in book_ids and b in book_ids and a != b:
            edges.add(tuple(sorted((a, b))))

    adjacency: dict[str, set[str]] = defaultdict(set)
    for a, b in edges:
        adjacency[a].add(b)
        adjacency[b].add(a)

    warnings: list[dict[str, Any]] = []
    seen: set[str] = set()
    for start in sorted(book_ids):
        if start in seen:
            continue
        stack = [start]
        comp = []
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            comp.append(node)
            stack.extend(adjacency.get(node, set()) - seen)
        n = len(comp)
        if n < min_size:
            continue
        internal = sum(1 for a, b in edges if a in comp and b in comp)
        possible = n * (n - 1) // 2
        density = internal / possible if possible else 0.0
        if density >= density_threshold:
            warnings.append(
                {
                    "status": "ADVISORY_UNMEASURED",
                    "kind": "DENSE_BRIDGE_CLUSTER",
                    "books": sorted(comp),
                    "n_books": n,
                    "internal_edges": internal,
                    "density": round(density, 3),
                    "population_below_10": len(book_ids) < 10,
                }
            )

    for owner_key, members in sorted(owners.items()):
        if len(members) >= 2:
            warnings.append(
                {
                    "status": "ADVISORY_UNMEASURED",
                    "kind": "SHARED_OWNER_KEY",
                    "owner_key": owner_key,
                    "books": sorted(members),
                    "n_books": len(members),
                    "population_below_10": len(book_ids) < 10,
                }
            )
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--books", default="data/books.jsonl")
    parser.add_argument("--bridges", default="data/bridges.jsonl")
    parser.add_argument("--strict", action="store_true", help="exit 1 on any advisory warning")
    args = parser.parse_args()
    books, errors = load_jsonl(args.books)
    bridges, bridge_errors = load_jsonl(args.bridges)
    errors.extend(bridge_errors)
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    warnings = find_clusters(books, bridges)
    for warning in warnings:
        print(json.dumps(warning, ensure_ascii=False, sort_keys=True))
    print(f"OK sybil_watch warnings={len(warnings)} population={len(books)} reading=UNMEASURED")
    return 1 if args.strict and warnings else 0


if __name__ == "__main__":
    sys.exit(main())