#!/usr/bin/env python3
"""Reconstruct the device-specific BSDIFF payload without running the installer."""
import bz2
import gzip
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


def signed(data):
    value = int.from_bytes(data, "little")
    return -(value & ((1 << 63) - 1)) if value >> 63 else value


def patch(old, delta):
    if delta[:8] != b"BSDIFF40":
        raise ValueError("Expected BSDIFF40 patch")
    ctrl_size, diff_size, output_size = [signed(delta[i:i + 8]) for i in (8, 16, 24)]
    ctrl = bz2.decompress(delta[32:32 + ctrl_size])
    diff = bz2.decompress(delta[32 + ctrl_size:32 + ctrl_size + diff_size])
    extra = bz2.decompress(delta[32 + ctrl_size + diff_size:])
    out = bytearray()
    old_pos = diff_pos = extra_pos = 0
    for cursor in range(0, len(ctrl), 24):
        x, y, z = [signed(ctrl[cursor + i:cursor + i + 8]) for i in (0, 8, 16)]
        if min(x, y) < 0 or len(out) + x + y > output_size:
            raise ValueError("Invalid patch control")
        block = bytearray(diff[diff_pos:diff_pos + x])
        for i in range(x):
            p = old_pos + i
            if 0 <= p < len(old):
                block[i] = (block[i] + old[p]) & 255
        out.extend(block)
        out.extend(extra[extra_pos:extra_pos + y])
        old_pos += x + z
        diff_pos += x
        extra_pos += y
    if len(out) != output_size:
        raise ValueError("Incorrect patch output size")
    return bytes(out)


def main():
    archive, directory = Path(sys.argv[1]), Path(sys.argv[2])
    directory.mkdir(parents=True, exist_ok=True)
    report = {}
    with zipfile.ZipFile(archive) as stream:
        for component in ("kernel", "dtb"):
            value = patch(stream.read(f"floyd/G960F-{component}"), stream.read(f"floyd/G965F-{component}"))
            (directory / component).write_bytes(value)
            report[component] = {"size": len(value), "sha256": hashlib.sha256(value).hexdigest(), "verify_markers": value.count(b"wait,verify")}
            if component == "kernel":
                versions = re.findall(rb"Linux version [^\x00\n]+", value)
                report[component]["versions"] = [x.decode("utf-8", "replace") for x in versions]
                a = value.find(b"IKCFG_ST")
                b = value.find(b"IKCFG_ED", a + 8)
                if a >= 0 and b > a:
                    config = gzip.decompress(value[a + 8:b])
                    (directory / "kernel.config").write_bytes(config)
                    report[component]["debug_config"] = [x.decode() for x in config.splitlines() if any(y in x for y in (b"CONFIG_SEC_DEBUG", b"CONFIG_PSTORE", b"CONFIG_PRINTK", b"CONFIG_IKCONFIG", b"CONFIG_PANIC"))]
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
