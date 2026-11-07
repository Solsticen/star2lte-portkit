#!/usr/bin/env python3
"""Record boot component hashes, header geometry, and ramdisk entries."""
import argparse
import gzip
import hashlib
import json
import lzma
import struct
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data = args.image.read_bytes()
    if data[:8] != b"ANDROID!":
        raise SystemExit("Missing Android boot header")
    fields = struct.unpack_from("<10I", data, 8)
    kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size, second_addr, tags_addr, page_size, dt_size, unused = fields
    if page_size not in (2048, 4096, 8192, 16384):
        raise SystemExit(f"Unexpected page size {page_size}")
    align = lambda n: (n + page_size - 1) // page_size * page_size
    offset = page_size
    args.out.mkdir(parents=True, exist_ok=True)
    components = {}
    for name, size in (("kernel", kernel_size), ("ramdisk", ramdisk_size), ("second", second_size), ("dtb", dt_size)):
        chunk = data[offset:offset + size]
        if len(chunk) != size:
            raise SystemExit(f"Truncated {name}")
        (args.out / name).write_bytes(chunk)
        components[name] = {"offset": offset, "size": size, "sha256": digest(chunk), "prefix": chunk[:16].hex()}
        offset += align(size)
    ramdisk = (args.out / "ramdisk").read_bytes()
    ramdisk_compression = "none"
    if ramdisk[:2] == b"\x1f\x8b":
        ramdisk = gzip.decompress(ramdisk)
        ramdisk_compression = "gzip"
    elif ramdisk[:1] == b"\x5d":
        ramdisk = lzma.decompress(ramdisk, format=lzma.FORMAT_ALONE)
        ramdisk_compression = "lzma"
    elif ramdisk[:6] == b"\xfd7zXZ\x00":
        ramdisk = lzma.decompress(ramdisk, format=lzma.FORMAT_XZ)
        ramdisk_compression = "xz"
    entries = []
    cursor = 0
    if ramdisk[:6] in (b"070701", b"070702"):
        while cursor < len(ramdisk):
            if ramdisk[cursor:cursor + 6] not in (b"070701", b"070702"):
                raise SystemExit(f"Bad cpio at {cursor}")
            values = [int(ramdisk[cursor + 6 + i * 8:cursor + 14 + i * 8], 16) for i in range(13)]
            mode, size, namesize = values[1], values[6], values[11]
            cursor += 110
            name = ramdisk[cursor:cursor + namesize - 1].decode("utf-8", "replace")
            cursor = (cursor + namesize + 3) & ~3
            payload = ramdisk[cursor:cursor + size]
            cursor = (cursor + size + 3) & ~3
            if name == "TRAILER!!!":
                break
            entries.append({"name": name, "mode": oct(mode), "size": size, "sha256": digest(payload)})
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise SystemExit(f"Unsafe cpio entry {name}")
            if mode & 0o170000 == 0o100000:
                target = args.out / "ramdisk-files" / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(payload)
    report = {
        "image": str(args.image), "size": len(data), "sha256": digest(data),
        "addresses": {"kernel": hex(kernel_addr), "ramdisk": hex(ramdisk_addr), "second": hex(second_addr), "tags": hex(tags_addr)},
        "page_size": page_size, "dt_size": dt_size, "unused": unused,
        "cmdline": (data[64:576].split(b"\0")[0] + data[608:1632].split(b"\0")[0]).decode("utf-8", "replace"),
        "components": components, "ramdisk_compression": ramdisk_compression,
        "ramdisk_entries": entries,
    }
    (args.out / "inventory.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    report.pop("ramdisk_entries")
    report["ramdisk_entry_count"] = len(entries)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
