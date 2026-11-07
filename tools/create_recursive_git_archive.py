#!/usr/bin/env python3
"""Create a deterministic tar.gz containing a Git tree and all initialized submodules."""

from __future__ import annotations

import argparse
import gzip
import io
import json
import subprocess
import tarfile
from pathlib import Path


def git(repo: Path, *args: str, binary: bool = False) -> bytes | str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise SystemExit(result.stderr.decode("utf-8", "replace").strip())
    return result.stdout if binary else result.stdout.decode().rstrip()


def submodules(repo: Path) -> list[tuple[str, str]]:
    output = str(git(repo, "submodule", "status", "--recursive"))
    result: list[tuple[str, str]] = []
    for raw in output.splitlines():
        if not raw or raw[0] == "-":
            raise SystemExit(f"uninitialized recursive submodule: {raw}")
        fields = raw[1:].split()
        if len(fields) < 2:
            raise SystemExit(f"cannot parse submodule status: {raw}")
        commit, relative = fields[:2]
        actual = str(git(repo / relative, "rev-parse", "HEAD"))
        if actual != commit:
            raise SystemExit(f"submodule drift: {relative} {actual} != {commit}")
        result.append((relative.replace("\\", "/"), commit))
    return sorted(result, key=lambda item: (item[0].count("/"), item[0]))


def add_git_tree(output: tarfile.TarFile, repo: Path, prefix: str) -> None:
    archive_bytes = git(repo, "archive", "--format=tar", "HEAD", binary=True)
    assert isinstance(archive_bytes, bytes)
    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:") as source:
        for member in source:
            if prefix:
                member.name = prefix.rstrip("/") + "/" + member.name
                if member.linkname and member.islnk():
                    member.linkname = prefix.rstrip("/") + "/" + member.linkname
            member.uid = 0
            member.gid = 0
            member.uname = "root"
            member.gname = "root"
            fileobj = source.extractfile(member) if member.isfile() else None
            output.addfile(member, fileobj)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    output_path = Path(args.output).resolve()
    head = str(git(repo, "rev-parse", "HEAD"))
    nested = submodules(repo)
    manifest = {
        "schema": 1,
        "root_commit": head,
        "submodules": [{"path": path, "commit": commit} for path, commit in nested],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.PAX_FORMAT) as output:
                add_git_tree(output, repo, "")
                for relative, _ in nested:
                    add_git_tree(output, repo / relative, relative)
                payload = json.dumps(manifest, indent=2, sort_keys=True).encode() + b"\n"
                info = tarfile.TarInfo(".portkit-recursive-manifest.json")
                info.size = len(payload)
                info.mode = 0o644
                info.mtime = 0
                info.uid = info.gid = 0
                info.uname = info.gname = "root"
                output.addfile(info, io.BytesIO(payload))
    print(f"created {output_path} ({output_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
