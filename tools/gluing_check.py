#!/usr/bin/env python3
"""Structural gluing-obstruction checker.

A GLUING_OBSTRUCTION needs three distinct book/row claims and three pairwise
bridge witnesses (DISPUTES / WITNESSES / CITATION). This is a structural witness
check, NOT a mathematical Cech cohomology computation; the mathematical layer
remains a separate implementation task.
"""

from __future__ import annotations

import argparse
import itertools
import sys
from typing import Any

from common import load_jsonl
from obstruction_check import check_obstructions

WITNESS_RELATIONS = {"DISPUTES", "WITNESSES", "CITATION"}


def _node(item: dict[str, Any]) -> tuple[str, str] | None:
    if not isinstance(item, dict):
        return None
    book = item.get("book_id")
    row = item.get("row_id")
    if isinstance(book, str) and isinstance(row, str):
        return (book, row)
    return None


def check_gluing(
    books: list[dict[str, Any]],
    bridges: list[dict[str, Any]],
    obstructions: list[dict[str, Any]],
) -> tuple[list[str], list[str]]:
    errors: list[str] = list(check_obstructions(books, obstructions))
    acknowledged: list[str] = []
    bridge_edges: set[tuple[tuple[str, str], tuple[str, str]]] = set()
    for bridge in bridges:
        if bridge.get("relation") not in WITNESS_RELATIONS:
            continue
        src = (bridge.get("from_book"), bridge.get("from_row"))
        dst = (bridge.get("to_book"), bridge.get("to_row"))
        if all(isinstance(x, str) for x in (*src, *dst)):
            bridge_edges.add((src, dst))
            bridge_edges.add((dst, src))

    for idx, obs in enumerate(obstructions, start=1):
        if obs.get("kind") != "GLUING_OBSTRUCTION":
            continue
        obs_id = obs.get("obstruction_id", f"obs[{idx}]")
        books_list = obs.get("books")
        claims = obs.get("claims")
        if not isinstance(books_list, list) or not isinstance(claims, list):
            errors.append(f"{obs_id}: GLUING_MALFORMED_CLAIMS")
            continue
        if len(books_list) != 3 or len(claims) != 3:
            errors.append(f"{obs_id}: GLUING_REQUIRES_THREE_BOOKS")
            continue
        nodes = [_node(c) for c in claims]
        if any(n is None for n in nodes) or len(set(nodes)) != 3:
            errors.append(f"{obs_id}: GLUING_CLAIMS_NOT_DISTINCT")
            continue
        missing = []
        for a, b in itertools.combinations(nodes, 2):
            if (a, b) not in bridge_edges:
                missing.append(f"{a[0]}:{a[1]} -- {b[0]}:{b[1]}")
        if missing:
            errors.append(f"{obs_id}: MISSING_GLUING_WITNESS " + "; ".join(missing))
        else:
            acknowledged.append(str(obs_id))
    return errors, acknowledged


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--books", default="data/books.jsonl")
    parser.add_argument("--bridges", default="data/bridges.jsonl")
    parser.add_argument("--obstructions", default="data/obstructions.jsonl")
    args = parser.parse_args()
    books, errors = load_jsonl(args.books)
    bridges, bridge_errors = load_jsonl(args.bridges)
    obstructions, obs_errors = load_jsonl(args.obstructions)
    errors.extend(bridge_errors)
    errors.extend(obs_errors)
    gluing_errors, acknowledged = check_gluing(books, bridges, obstructions)
    errors.extend(gluing_errors)
    for obs_id in acknowledged:
        print(f"OBSTRUCTION_CLASS_NONZERO {obs_id}")
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(f"OK gluing acknowledged={len(acknowledged)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())