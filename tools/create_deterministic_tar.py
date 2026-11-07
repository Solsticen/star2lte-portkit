#!/usr/bin/env python3
"""Create a deterministic tar.gz from a directory tree."""

from __future__ import annotations

import argparse
import gzip
import os
import tarfile
from pathlib import Path


def normalized_info(path: Path, name: str) -> tarfile.TarInfo:
    stat = path.lstat()
    info = tarfile.TarInfo(name)
    info.mtime = 0
    info.uid = info.gid = 0
    info.uname = info.gname = "root"
    if path.is_symlink():
        info.type = tarfile.SYMTYPE
        info.mode = 0o777
        info.linkname = os.readlink(path)
    elif path.is_dir():
        info.type = tarfile.DIRTYPE
        info.mode = 0o755
    elif path.is_file():
        info.type = tarfile.REGTYPE
        info.mode = 0o755 if stat.st_mode & 0o111 else 0o644
        info.size = stat.st_size
    else:
        raise SystemExit(f"unsupported filesystem entry: {path}")
    return info


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--prefix",
        default="",
        help="archive path placed before every source path (for example caches/modules-2)",
    )
    parser.add_argument(
        "--exclude-name",
        action="append",
        default=[],
        help="exclude an entry by basename; may be repeated",
    )
    args = parser.parse_args()

    source = Path(args.source).resolve()
    output_path = Path(args.output).resolve()
    if not source.is_dir():
        raise SystemExit(f"source directory does not exist: {source}")
    excluded = set(args.exclude_name)
    prefix = args.prefix.strip("/")
    entries = sorted(
        (path for path in source.rglob("*") if path.name not in excluded),
        key=lambda path: path.relative_to(source).as_posix(),
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.PAX_FORMAT) as archive:
                if prefix:
                    prefix_info = tarfile.TarInfo(prefix)
                    prefix_info.type = tarfile.DIRTYPE
                    prefix_info.mode = 0o755
                    prefix_info.mtime = 0
                    prefix_info.uid = prefix_info.gid = 0
                    prefix_info.uname = prefix_info.gname = "root"
                    archive.addfile(prefix_info)
                for path in entries:
                    relative = path.relative_to(source).as_posix()
                    name = f"{prefix}/{relative}" if prefix else relative
                    info = normalized_info(path, name)
                    with path.open("rb") if info.isfile() else _NullContext() as stream:
                        archive.addfile(info, stream if info.isfile() else None)

    print(f"created {output_path} ({output_path.stat().st_size:,} bytes, {len(entries):,} entries)")
    return 0


class _NullContext:
    def __enter__(self):
        return None

    def __exit__(self, *_: object) -> None:
        return None


if __name__ == "__main__":
    raise SystemExit(main())
