#!/usr/bin/env python3
"""Validate a single-ref shallow Git bundle header and stream its PACK payload."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path


def fail(message: str) -> "NoReturn":
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    if len(sys.argv) != 4:
        fail("usage: import_bundle_snapshot.py BUNDLE COMMIT REF")
    path = Path(sys.argv[1])
    expected_commit = sys.argv[2].lower()
    expected_ref = sys.argv[3]
    if len(expected_commit) != 40 or any(c not in "0123456789abcdef" for c in expected_commit):
        fail("expected commit must be a full lowercase SHA-1")

    with path.open("rb") as source:
        signature = source.readline()
        if signature not in (b"# v2 git bundle\n", b"# v3 git bundle\n"):
            fail(f"unsupported bundle signature: {signature!r}")
        refs: list[tuple[str, str]] = []
        while True:
            line = source.readline()
            if not line:
                fail("bundle header ended before PACK payload")
            if line in (b"\n", b"\n"):
                break
            if line.startswith((b"-", b"@")):
                fail("prerequisite or capability lines are not allowed in the locked snapshot bundle")
            try:
                commit, ref = line.decode("ascii").strip().split(" ", 1)
            except (UnicodeDecodeError, ValueError) as exc:
                fail(f"malformed bundle reference line: {line!r} ({exc})")
            refs.append((commit.lower(), ref))
        if refs != [(expected_commit, expected_ref)]:
            fail(f"bundle refs do not match the lock: {refs!r}")
        prefix = source.read(12)
        if len(prefix) != 12 or prefix[:4] != b"PACK":
            fail("bundle has no valid PACK payload")
        try:
            sys.stdout.buffer.write(prefix)
            shutil.copyfileobj(source, sys.stdout.buffer, length=16 * 1024 * 1024)
        except BrokenPipeError:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
