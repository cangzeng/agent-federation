"""Shared helpers for AGENT Federation checks (stdlib only)."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

HEX64 = re.compile(r"^[0-9a-f]{64}$")
BOOK_ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,39}$")
OWNER_KEY = re.compile(r"^(ed25519|sha256):[0-9a-f]{64}$")
BRIDGE_ID = re.compile(r"^BRG-[A-Z0-9][A-Z0-9-]{3,40}$")
OBSTRUCTION_ID = re.compile(r"^OBS-[A-Z0-9][A-Z0-9-]{3,40}$")
HTTPS_URL = re.compile(r"^https://\S+$")


def load_jsonl(path: str | Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Load a JSONL file, returning records and line-level errors."""
    p = Path(path)
    errors: list[str] = []
    records: list[dict[str, Any]] = []
    if not p.exists():
        return records, [f"{p}: file not found"]
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as exc:
        return records, [f"{p}: cannot read: {exc}"]
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{p}:{lineno}: invalid JSON: {exc.msg}")
            continue
        if not isinstance(obj, dict):
            errors.append(f"{p}:{lineno}: each JSONL line must be an object")
            continue
        records.append(obj)
    return records, errors


def is_iso_datetime(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None


def is_https_url(value: Any) -> bool:
    return isinstance(value, str) and bool(HTTPS_URL.match(value))


def require_keys(
    obj: dict[str, Any],
    required: set[str],
    allowed: set[str],
    prefix: str,
    errors: list[str],
) -> bool:
    missing = sorted(required - set(obj))
    extra = sorted(set(obj) - allowed)
    for key in missing:
        errors.append(f"{prefix}: missing field {key!r}")
    for key in extra:
        errors.append(f"{prefix}: unexpected field {key!r}")
    return not missing and not extra
