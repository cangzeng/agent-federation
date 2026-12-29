#!/usr/bin/env python3
"""Finite Cech H^1(Z/2) gluing-obstruction checker for a triple cover.

For a GLUING_OBSTRUCTION on three distinct claims U0, U1, U2, the three
pairwise bridge witnesses carry an explicit Z/2 transition value
``z2_transition`` in {0, 1}.  The Cech 1-cochain is c(Ui,Uj) = z2_transition.
Its coboundary on the 2-simplex is

    (delta c)(U0,U1,U2) = c(U0,U1) + c(U1,U2) + c(U0,U2)  (mod 2).

A value of 1 is a nonzero class in H^1 of the triple cover and justifies
``OBSTRUCTION_CLASS_NONZERO``.  A value of 0 is a coboundary (trivial class),
so a record labelling it a gluing obstruction is rejected.

This is the finite mathematical calculation; the older structural-witness
rule (three distinct claims + three pairwise bridges) is a precondition.
"""

from __future__ import annotations

import argparse
import itertools
import sys
from collections import defaultdict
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


def _edge_key(a: tuple[str, str], b: tuple[str, str]) -> tuple[tuple[str, str], tuple[str, str]]:
    return (a, b) if a < b else (b, a)


def check_gluing(
    books: list[dict[str, Any]],
    bridges: list[dict[str, Any]],
    obstructions: list[dict[str, Any]],
) -> tuple[list[str], list[str]]:
    errors: list[str] = list(check_obstructions(books, obstructions))
    acknowledged: list[str] = []

    # Each unordered pair of claim nodes maps to the set of Z/2 transition
    # values supplied by eligible bridges. Parallel bridges must agree.
    transitions: dict[tuple[tuple[str, str], tuple[str, str]], set[int]] = defaultdict(set)
    for bridge in bridges:
        if bridge.get("relation") not in WITNESS_RELATIONS:
            continue
        src = (bridge.get("from_book"), bridge.get("from_row"))
        dst = (bridge.get("to_book"), bridge.get("to_row"))
        if not all(isinstance(x, str) for x in (*src, *dst)):
            continue
        value = bridge.get("z2_transition")
        if value in (0, 1) and not isinstance(value, bool):
            transitions[_edge_key(src, dst)].add(int(value))

    for idx, obs in enumerate(obstructions, start=1):
        if obs.get("kind") != "GLUING_OBSTRUCTION":
            continue
        obs_id = str(obs.get("obstruction_id", f"obs[{idx}]"))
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

        edge_values: list[int] = []
        missing: list[str] = []
        missing_transition: list[str] = []
        ambiguous: list[str] = []
        for a, b in itertools.combinations(nodes, 2):
            values = transitions.get(_edge_key(a, b))
            if not values:
                # distinguish missing bridge from bridge without z2_transition
                has_bridge = any(
                    br.get("relation") in WITNESS_RELATIONS
                    and {((br.get("from_book"), br.get("from_row")), (br.get("to_book"), br.get("to_row")))} == {_edge_key(a, b)}
                    for br in bridges
                )
                if has_bridge:
                    missing_transition.append(f"{a[0]}:{a[1]} -- {b[0]}:{b[1]}")
                else:
                    missing.append(f"{a[0]}:{a[1]} -- {b[0]}:{b[1]}")
                continue
            if len(values) > 1:
                ambiguous.append(f"{a[0]}:{a[1]} -- {b[0]}:{b[1]}")
                continue
            edge_values.append(next(iter(values)))
        if missing:
            errors.append(f"{obs_id}: MISSING_GLUING_WITNESS " + "; ".join(missing))
            continue
        if missing_transition:
            errors.append(f"{obs_id}: MISSING_Z2_TRANSITION " + "; ".join(missing_transition))
            continue
        if ambiguous:
            errors.append(f"{obs_id}: AMBIGUOUS_Z2_TRANSITION " + "; ".join(ambiguous))
            continue

        coboundary = sum(edge_values) % 2
        if coboundary == 0:
            errors.append(f"{obs_id}: GLUING_CLASS_TRIVIAL_COBOUNDARY")
        else:
            acknowledged.append(obs_id)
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
        print(f"OBSTRUCTION_CLASS_NONZERO {obs_id} cech_z2=1")
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(f"OK gluing acknowledged={len(acknowledged)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())