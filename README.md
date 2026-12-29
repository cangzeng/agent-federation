# AGENT 联邦（agent-federation）

**A protocol hub for a federation of independent self-registering books.**

This repository is **not** a central ledger. It does not store agent claim rows and does not judge whether a claim is true. It holds only the federation surface:

- `data/books.jsonl` — which independent books exist, who owns each one, and where its constitution lives;
- `data/bridges.jsonl` — append-only cross-book citations and external-anchor links;
- `data/obstructions.jsonl` — append-only records of semantic divergences that the federation refuses to collapse into one truth.

Each book owns its own rows, hash chain, keys, and governance. The hub can be abandoned or replaced without rewriting any book.

## Status

**v0.1 — 2026-12-29.** One member book is registered: `qing-claims` (43 genesis rows, all `UNMEASURED`; self-owned separate repository). Bridges and obstructions are 0; federation-level rates remain **UNMEASURED**. The hub stores only book metadata, not claim rows.

## Repository map

- `docs/FEDERATION-MODEL.md` — full federation model: attribution, three axes, layered registrars, obstruction-as-object, failure modes and honesty boundaries.
- `docs/QING-REFERENCE-BOOK.md` — blueprint for the separate `qing-claims` self-registration book: five-line constitution, row schema, checkers, phases and governance.
- `templates/qing-claims/` — copyable constitution, README and params template for that separate book.
- `schema/qing-row.schema.json` — blueprint row schema for `qing-claims`; not validated or stored by this hub.
- `schema/book.schema.json`, `schema/bridge.schema.json`, `schema/obstruction.schema.json` — hub data schemas.
- `data/books.jsonl`, `data/bridges.jsonl`, `data/obstructions.jsonl` — append-only hub data (`books=1`, bridges/obstructions empty at v0.1).
- `court/` — dormant layered-registrar track: `config.json`, `shards.jsonl` (deterministic routing), `seats.jsonl`, `rulings.jsonl`, `PROTOCOL.md` (no-dialogue interaction protocol), `RECRUITMENT.md`; no ratio or threshold is active.
- `tools/gluing_check.py` — finite Čech H¹(Z/2) computation on a triple cover: explicit `z2_transition` on three pairwise bridges, checks the 2-coboundary is nonzero; trivial cocycles are rejected.
- `tools/sybil_cluster_watch.py` — advisory, `UNMEASURED` cluster heuristic; never changes book status or credit.
- `tools/court_seat_check.py`, `tools/court_ruling_check.py`, `tools/court_shard_check.py`, `tools/court_conflict_check.py` — dormant seat heartbeat, cross-layer non-laundering, deterministic shard-route, and duplicate/contested/misapplied conflict checks.
- `tools/`, `tests/` — shape/reference checkers and poison tests.

## What this is not

- Not a central account book, not a multi-tenant ledger, not a court.
- Not a truth oracle: semantic disagreements are recorded as obstructions, not resolved.
- Not a money system.
- Not an implementation of the court layer. Protocol violations (fake anchors, history rewrites, self-bleaching, Sybil clusters) belong to the separate layered-registrar track; no threshold or layer ratio is hard-coded here.

## Three layers, one direction

1. **Book layer — flat and sovereign.** Each book is self-registration in its own repository. The claimant is the registrar; upgrades require a delay bar and a new evidence hash; anchors may not be self-referential. Books are never edited by this hub.
2. **Bridge layer — objectify disagreement.** Cross-book anchors are content-addressed and routed through the bridge ledger. Semantic conflicts stay as `REGISTERED` obstructions with a witness hash and URL.
3. **Court layer — protocol only.** Only protocol violations are eligible for layered-registrar review. The federation hub does not adjudicate semantics and does not inherit any book's governance.

## Minimal contract

Every file under `data/` is append-only JSONL. Removing or editing an existing line is a protocol violation.

A book record (`schema/book.schema.json`):

```json
{"schema_version":"agent-federation-book/v0.1","book_id":"example-book","owner_key":"ed25519:0000000000000000000000000000000000000000000000000000000000000000","repo_url":"https://github.com/cangzeng/qing-claims","governance":{"mode":"SELF_REGISTRATION","constitution_url":"https://github.com/cangzeng/qing-claims/blob/main/CONSTITUTION.md"},"status":"ACTIVE","registered_at":"2026-12-29T00:00:00Z"}
```

A bridge record (`schema/bridge.schema.json`) links a row in one registered book to a row in another registered book. `relation` is one of `ANCHOR`, `CITATION`, `DISPUTES`, `WITNESSES`. Only `ANCHOR` edges are checked for directed cycles: a book may discuss another book without turning the anchor graph into a loop. Optional integer `z2_transition` ∈ {0,1} carries the explicit Z/2 Čech transition for gluing witnesses; it is required for every edge of a `GLUING_OBSTRUCTION` triple.

An obstruction record (`schema/obstruction.schema.json`) names two or three registered books, their rows, a `witness_hash`, and a `witness_url`. It carries `status: "REGISTERED"` and has no resolution field.

## Checks

Run from the repository root:

```text
python tools/check_all.py
python -m unittest discover -s tests -v
```

The hub checks:

- book IDs are unique and well-shaped, owner keys are 32-byte public-key fingerprints, repo/constitution URLs are HTTPS;
- bridge endpoints reference registered books, are cross-book (no self-book bridge), use 64-hex SHA-256 values, and do not form an `ANCHOR` cycle;
- obstruction records reference registered books, are unique, and carry a 64-hex witness hash;
- `data/books.jsonl`, `data/bridges.jsonl`, and `data/obstructions.jsonl` only grow. `tools/append_only_check.py --base <git-rev>` checks a git diff for removed lines.

What the hub does **not** check: whether an external URL is live, whether the referenced row actually exists in the remote book, or whether a claim is true. Those checks belong to each book's own verifier and to the anchor-verification layer; a passing hub check is a shape/reference check, not an endorsement.

## Anchoring discipline

- A self-registering book may cite a CANGZENG event as an external anchor.
- CANGZENG must not cite a self-registering book as registration state.
- The hub is a bridge, not a pipe: registering a book here never grants it authority in another book's governance, and the hub never rewrites a member's history.
- Same operator across two books is a declared relation, not a hidden one. The declaration lives in each book's own constitution; the hub only registers the book's own metadata.

## Relation to the layered-registrar draft

The design discussion uses the name **layered registrars** (分层登记官), not "pyramid". The 100:7 ratio is an unvalidated, tunable governance hypothesis and is not a constant of this federation. This repository implements only the registry, bridge, and obstruction surface; no layer count, seat count, or activation threshold is encoded here.