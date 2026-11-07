#!/usr/bin/env python3
"""Verify every Git LFS path against the SHA-256 stored in the locked commit."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
from pathlib import Path


LINE = re.compile(r"^([0-9a-f]{64}) ([*-]) (.+)$")
POINTER = re.compile(
    rb"^version https://git-lfs.github.com/spec/v1\n"
    rb"oid sha256:[0-9a-f]{64}\nsize [0-9]+\n?$"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(8 * 1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("--expected-count", type=int, required=True)
    parser.add_argument("--expected-bytes", type=int, required=True)
    args = parser.parse_args()

    source = Path(args.source).resolve()
    process = subprocess.run(
        ["git", "-C", str(source), "lfs", "ls-files", "--long"],
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if process.returncode:
        raise SystemExit(process.stderr.strip() or "git lfs ls-files failed")

    rows: list[tuple[str, str, Path]] = []
    for raw in process.stdout.splitlines():
        match = LINE.fullmatch(raw)
        if not match:
            raise SystemExit(f"unexpected git lfs output: {raw!r}")
        expected, state, relative = match.groups()
        path = (source / relative).resolve()
        if source not in path.parents:
            raise SystemExit(f"unsafe Git LFS path: {relative}")
        rows.append((expected, state, path))

    if len(rows) != args.expected_count:
        raise SystemExit(
            f"Git LFS path count mismatch: {len(rows)} != {args.expected_count}"
        )

    total = 0
    for expected, state, path in rows:
        if state != "*":
            raise SystemExit(f"Git LFS pointer was not materialized: {path}")
        if not path.is_file():
            raise SystemExit(f"Git LFS file is missing: {path}")
        actual = sha256(path)
        if actual != expected:
            raise SystemExit(f"Git LFS SHA-256 mismatch: {path}: {actual} != {expected}")
        total += path.stat().st_size

    if total != args.expected_bytes:
        raise SystemExit(f"Git LFS byte count mismatch: {total} != {args.expected_bytes}")

    remaining: list[Path] = []
    for path in source.rglob("*"):
        try:
            relative = path.relative_to(source)
            if ".git" in relative.parts or not path.is_file() or path.stat().st_size > 1024:
                continue
            if POINTER.fullmatch(path.read_bytes()):
                remaining.append(relative)
        except OSError:
            continue
    if remaining:
        raise SystemExit(f"unmaterialized Git LFS pointer remains: {remaining[0]}")

    print(f"verified {len(rows)} materialized Git LFS paths ({total:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
