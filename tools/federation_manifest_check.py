#!/usr/bin/env python3
"""Validate data/books.jsonl (AGENT Federation registry)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from common import (
    BOOK_ID,
    OWNER_KEY,
    HTTPS_URL,
    is_iso_datetime,
    load_jsonl,
    require_keys,
)

REQUIRED = {
    "schema_version",
    "book_id",
    "owner_key",
    "repo_url",
    "governance",
    "status",
    "registered_at",
}
ALLOWED = REQUIRED | {"display_name"}
MODES = {"SELF_REGISTRATION", "OTHER_DECLARED"}
STATUSES = {"ACTIVE", "SUSPENDED", "RETIRED"}


def check_books(records: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_urls: set[str] = set()
    for index, rec in enumerate(records, start=1):
        prefix = f"books[{index}]"
        if not require_keys(rec, REQUIRED, ALLOWED, prefix, errors):
            continue
        if rec["schema_version"] != "agent-federation-book/v0.1":
            errors.append(f"{prefix}: bad schema_version")
        book_id = rec["book_id"]
        if not isinstance(book_id, str) or not BOOK_ID.match(book_id):
            errors.append(f"{prefix}: bad book_id")
        elif book_id in seen_ids:
            errors.append(f"{prefix}: duplicate book_id {book_id!r}")
        else:
            seen_ids.add(book_id)
        owner_key = rec["owner_key"]
        if not isinstance(owner_key, str) or not OWNER_KEY.match(owner_key):
            errors.append(f"{prefix}: bad owner_key (expected ed25519|sha256:<64 hex>)")
        repo_url = rec["repo_url"]
        if not isinstance(repo_url, str) or not HTTPS_URL.match(repo_url):
            errors.append(f"{prefix}: repo_url must be an https URL")
        elif repo_url in seen_urls:
            errors.append(f"{prefix}: duplicate repo_url {repo_url!r}")
        else:
            seen_urls.add(repo_url)
        if "display_name" in rec:
            dn = rec["display_name"]
            if not isinstance(dn, str) or not (1 <= len(dn) <= 120):
                errors.append(f"{prefix}: bad display_name")
        gov = rec["governance"]
        if not isinstance(gov, dict):
            errors.append(f"{prefix}: governance must be an object")
        else:
            if set(gov) != {"mode", "constitution_url"}:
                errors.append(f"{prefix}: governance must have exactly mode and constitution_url")
            else:
                if gov["mode"] not in MODES:
                    errors.append(f"{prefix}: bad governance.mode")
                if not isinstance(gov["constitution_url"], str) or not HTTPS_URL.match(gov["constitution_url"]):
                    errors.append(f"{prefix}: governance.constitution_url must be https")
        if rec["status"] not in STATUSES:
            errors.append(f"{prefix}: bad status")
        if not is_iso_datetime(rec["registered_at"]):
            errors.append(f"{prefix}: registered_at must be ISO-8601 with timezone")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default="data/books.jsonl")
    args = parser.parse_args()
    records, errors = load_jsonl(args.path)
    errors.extend(check_books(records))
    if errors:
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print(f"OK books={len(records)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
