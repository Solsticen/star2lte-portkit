#!/usr/bin/env python3
"""Restore nested Git repositories from a sealed recursive source snapshot."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path, PurePosixPath


COMMIT_RE = re.compile(r"[0-9a-f]{40}")
FIXED_GIT_ENV = {
    "GIT_AUTHOR_NAME": "port-kit",
    "GIT_AUTHOR_EMAIL": "port-kit@localhost",
    "GIT_AUTHOR_DATE": "2000-01-01T00:00:00+00:00",
    "GIT_COMMITTER_NAME": "port-kit",
    "GIT_COMMITTER_EMAIL": "port-kit@localhost",
    "GIT_COMMITTER_DATE": "2000-01-01T00:00:00+00:00",
}


def fail(message: str) -> None:
    raise SystemExit(message)


def git(repo: Path, *args: str, env: dict[str, str] | None = None) -> str:
    command_env = os.environ.copy()
    if env:
        command_env.update(env)
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=command_env,
        check=False,
    )
    if result.returncode:
        fail(result.stderr.strip() or f"git {' '.join(args)} failed in {repo}")
    return result.stdout.rstrip()


def checked_relative_path(value: object) -> PurePosixPath:
    if not isinstance(value, str) or not value:
        fail("recursive snapshot contains an invalid submodule path")
    relative = PurePosixPath(value)
    if relative.is_absolute() or relative == PurePosixPath(".") or ".." in relative.parts:
        fail(f"unsafe recursive submodule path: {value!r}")
    if str(relative) != value or "\\" in value:
        fail(f"non-canonical recursive submodule path: {value!r}")
    return relative


def load_manifest(root: Path, expected_root_commit: str) -> list[tuple[PurePosixPath, str]]:
    manifest_path = root / ".portkit-recursive-manifest.json"
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read recursive snapshot manifest: {exc}")
    if not isinstance(data, dict) or data.get("schema") != 1:
        fail("unsupported recursive snapshot manifest schema")
    root_commit = data.get("root_commit")
    if root_commit != expected_root_commit or not isinstance(root_commit, str) or not COMMIT_RE.fullmatch(root_commit):
        fail(f"recursive snapshot root drift: {root_commit!r} != {expected_root_commit}")
    records = data.get("submodules")
    if not isinstance(records, list) or not records:
        fail("recursive snapshot manifest has no submodules")

    result: list[tuple[PurePosixPath, str]] = []
    seen: set[PurePosixPath] = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != {"path", "commit"}:
            fail("recursive snapshot contains an invalid submodule record")
        relative = checked_relative_path(record["path"])
        commit = record["commit"]
        if not isinstance(commit, str) or not COMMIT_RE.fullmatch(commit):
            fail(f"invalid locked commit for {relative}: {commit!r}")
        if relative in seen:
            fail(f"duplicate recursive submodule path: {relative}")
        seen.add(relative)
        result.append((relative, commit))
    return result


def initialize_snapshot(repo: Path, locked_commit: str) -> None:
    if not repo.is_dir():
        fail(f"recursive submodule directory is missing: {repo}")
    if (repo / ".git").exists():
        fail(f"recursive submodule already contains Git metadata: {repo}")
    git(repo, "init", "-q", "-b", "port-kit-snapshot")
    git(repo, "config", "user.name", "port-kit")
    git(repo, "config", "user.email", "port-kit@localhost")
    # The sealed recursive archives were materialized on Windows, so text
    # files may contain CRLF even though the locked upstream blobs use LF.
    # Let Git normalize text into the index while leaving binary data intact;
    # downstream git-am patch preimages are keyed to those canonical blobs.
    git(repo, "config", "core.autocrlf", "true")
    git(repo, "config", "portkit.originalCommit", locked_commit)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", f"locked recursive snapshot {locked_commit}", env=FIXED_GIT_ENV)
    git(repo, "config", "core.autocrlf", "input")
    if git(repo, "status", "--porcelain"):
        fail(f"recursive submodule is not clean after restoration: {repo}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root")
    parser.add_argument("expected_root_commit")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        fail(f"recursive snapshot root is missing: {root}")
    if not COMMIT_RE.fullmatch(args.expected_root_commit):
        fail(f"invalid expected root commit: {args.expected_root_commit!r}")
    records = load_manifest(root, args.expected_root_commit)
    for relative, commit in sorted(records, key=lambda item: (-len(item[0].parts), str(item[0]))):
        repo = (root / Path(*relative.parts)).resolve()
        try:
            repo.relative_to(root)
        except ValueError:
            fail(f"recursive submodule escapes snapshot root: {relative}")
        initialize_snapshot(repo, commit)
        print(f"restored nested Git snapshot: {relative} ({commit})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
