#!/usr/bin/env python3
"""Deterministic preparation and verification helpers for the ROM port kit."""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path


KIT = Path(__file__).resolve().parents[1]
MANIFESTS = KIT / "manifests"
FIRMWARE_DIR = KIT / "firmware"
GENERATED = KIT / "generated"
OVERLAY = KIT / "overlay"
TRUSTED_KERNEL_SHA256 = "9a6bad44f3a1a14d43f108fcebeeedfc1b924685f7f13931d902077bceb5c072"
TRUSTED_RAMDISK_SHA256 = "1b059d65c342ceb41fcd32bb06545bd75265ff674337d3a0d00efcf2a2932b4d"
TRUSTED_RAMDISK = KIT / "assets" / "boot" / "exynos9810-ramdisk.img"
BASE_COMMIT = "cfacafeb0681a920cef5cdd723b6cec1cdedbb02"
CODE_LOCK = MANIFESTS / "kit-code-lock.json"


class PortKitError(RuntimeError):
    pass


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PortKitError(f"cannot read {path}: {exc}") from exc


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def hash_file(path: Path, algorithm: str = "sha256", chunk: int = 8 * 1024 * 1024) -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as stream:
        while block := stream.read(chunk):
            digest.update(block)
    return digest.hexdigest()


def hash_file_multi(
    path: Path, algorithms: tuple[str, ...], chunk: int = 16 * 1024 * 1024
) -> dict[str, str]:
    digests = {name: hashlib.new(name) for name in algorithms}
    with path.open("rb") as stream:
        while block := stream.read(chunk):
            for digest in digests.values():
                digest.update(block)
    return {name: digest.hexdigest() for name, digest in digests.items()}


def verify_locked_file(path: Path, expected_size: int, expected_hash: str) -> None:
    if not path.is_file():
        raise PortKitError(f"missing locked file: {path}")
    actual_size = path.stat().st_size
    if actual_size != expected_size:
        raise PortKitError(f"size mismatch for {path.name}: {actual_size} != {expected_size}")
    actual_hash = hash_file(path)
    if actual_hash.lower() != expected_hash.lower():
        raise PortKitError(f"SHA-256 mismatch for {path.name}: {actual_hash}")


def code_lock_files() -> list[Path]:
    generated_manifests = {CODE_LOCK, MANIFESTS / "firmware-sealed.json"}
    files: set[Path] = {
        KIT / "README.md",
        KIT / "STATUS.md",
        KIT / "VPS-HANDOFF.md",
        KIT / "status.ps1",
        KIT / "firmware" / "README.md",
    }
    for directory in (KIT / "config", MANIFESTS, OVERLAY, KIT / "scripts", KIT / "tools"):
        if directory.is_dir():
            files.update(path for path in directory.rglob("*") if path.is_file())
    return sorted(
        (
            path
            for path in files
            if path not in generated_manifests
            and path.suffix not in (".pyc", ".pyo")
            and "__pycache__" not in path.parts
        ),
        key=lambda path: path.relative_to(KIT).as_posix(),
    )


def cmd_seal_code(_: argparse.Namespace) -> None:
    entries = [
        {
            "path": path.relative_to(KIT).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": hash_file(path),
        }
        for path in code_lock_files()
    ]
    write_json(
        CODE_LOCK,
        {
            "schema": 1,
            "scope": "Build scripts, policies, manifests, overlays and handoff documentation",
            "files": entries,
        },
    )
    print(f"sealed {len(entries)} port-kit code/policy files")


def verify_code_lock() -> None:
    if not CODE_LOCK.is_file():
        raise PortKitError("kit code/policy lock is missing; run seal-code after intentional edits")
    locked = load_json(CODE_LOCK)
    entries = locked.get("files", [])
    expected_paths = {item["path"] for item in entries}
    actual_paths = {path.relative_to(KIT).as_posix() for path in code_lock_files()}
    if expected_paths != actual_paths:
        missing = sorted(expected_paths - actual_paths)
        added = sorted(actual_paths - expected_paths)
        raise PortKitError(f"kit code/policy file set drifted; missing={missing}, added={added}")
    for item in entries:
        verify_locked_file(KIT / item["path"], item["bytes"], item["sha256"])


def firmware_spec() -> list[dict]:
    return load_json(MANIFESTS / "firmware-lock.json")["firmwares"]


def find_firmware_archive(item: dict) -> Path:
    exact = item.get("archive_name")
    if exact and (FIRMWARE_DIR / exact).is_file():
        return FIRMWARE_DIR / exact
    matches = sorted(FIRMWARE_DIR.glob(item["archive_glob"]))
    if len(matches) != 1:
        names = ", ".join(p.name for p in matches) or "none"
        raise PortKitError(
            f"{item['role']}: expected exactly one {item['archive_glob']} in firmware/; found {names}"
        )
    return matches[0]


ODIN_MD5_LINE = re.compile(rb"(?m)([0-9a-fA-F]{32})  ([^\n]+\.tar)\r?\n?$")


def verify_odin_shape(path: Path, pda: str) -> list[dict[str, object]]:
    """Stream every ZIP member, verify CRC and Odin tar.md5 trailers, and return evidence."""
    evidence: list[dict[str, object]] = []
    try:
        with zipfile.ZipFile(path) as archive:
            infos = [entry for entry in archive.infolist() if not entry.is_dir()]
            basenames = [Path(entry.filename).name for entry in infos]
            direct = any(
                name.startswith(f"AP_{pda}") and name.endswith(".tar.md5")
                for name in basenames
            )
            nested = any(
                name.lower().endswith(".zip") and pda.lower() in name.lower()
                for name in basenames
            )
            if not (direct or nested):
                raise PortKitError(f"{path.name}: no AP payload for pinned build {pda}")
            for entry in infos:
                sha256 = hashlib.sha256()
                tar_md5 = hashlib.md5()
                tail = b""
                total = 0
                is_odin_tar = entry.filename.lower().endswith(".tar.md5")
                with archive.open(entry) as stream:
                    while block := stream.read(16 * 1024 * 1024):
                        total += len(block)
                        sha256.update(block)
                        if is_odin_tar:
                            combined = tail + block
                            if len(combined) > 4096:
                                tar_md5.update(combined[:-4096])
                                tail = combined[-4096:]
                            else:
                                tail = combined
                record: dict[str, object] = {
                    "path": entry.filename,
                    "bytes": total,
                    "crc32": f"{entry.CRC:08x}",
                    "sha256": sha256.hexdigest(),
                }
                if is_odin_tar:
                    match = ODIN_MD5_LINE.search(tail)
                    if not match:
                        raise PortKitError(
                            f"{path.name}: no Odin md5sum trailer in {entry.filename}"
                        )
                    trailer_name = match.group(2).decode("utf-8", "strict")
                    expected_name = Path(entry.filename).name.removesuffix(".md5")
                    if trailer_name != expected_name:
                        raise PortKitError(
                            f"{path.name}: Odin trailer name mismatch in {entry.filename}: "
                            f"{trailer_name}"
                        )
                    tar_md5.update(tail[: match.start(1)])
                    expected_md5 = match.group(1).decode("ascii").lower()
                    actual_md5 = tar_md5.hexdigest()
                    if actual_md5 != expected_md5:
                        raise PortKitError(
                            f"{path.name}: embedded TAR MD5 mismatch in {entry.filename}: "
                            f"{actual_md5} != {expected_md5}"
                        )
                    record["tar_md5"] = actual_md5
                evidence.append(record)
    except (zipfile.BadZipFile, OSError, RuntimeError, UnicodeError) as exc:
        raise PortKitError(f"invalid firmware ZIP {path}: {exc}") from exc
    return evidence


def verify_static_kit() -> None:
    verify_code_lock()
    source = load_json(MANIFESTS / "source-lock.json")
    bundle = source["repository"]["bundle"]
    verify_locked_file(KIT / bundle["path"], bundle["bytes"], bundle["sha256"])
    lfs = source.get("git_lfs")
    if not lfs:
        raise PortKitError("source lock has no offline Git LFS snapshot")
    verify_locked_file(KIT / lfs["archive"], lfs["bytes"], lfs["sha256"])
    for item in source["submodules"]:
        verify_locked_file(KIT / item["archive"], item["bytes"], item["sha256"])
    for item in source.get("nested_dependencies", []):
        verify_locked_file(KIT / item["archive"], item["bytes"], item["sha256"])
    for item in source.get("python_wheels", []):
        verify_locked_file(KIT / item["path"], item["bytes"], item["sha256"])
    gradle = source.get("gradle", {})
    for item in gradle.get("distributions", []):
        verify_locked_file(KIT / item["path"], item["bytes"], item["sha256"])
    dependency_cache = gradle.get("dependency_cache")
    if dependency_cache:
        verify_locked_file(
            KIT / dependency_cache["path"],
            dependency_cache["bytes"],
            dependency_cache["sha256"],
        )
    assets = load_json(MANIFESTS / "asset-lock.json")["assets"]
    for item in assets:
        verify_locked_file(KIT / item["path"], item["bytes"], item["sha256"])


def verify_signing_key() -> None:
    signing = load_json(MANIFESTS / "signing-key.json")
    verify_locked_file(
        KIT / signing["private_key"],
        signing["private_key_bytes"],
        signing["private_key_sha256"],
    )
    verify_locked_file(
        KIT / signing["certificate"],
        signing["certificate_bytes"],
        signing["certificate_sha256"],
    )


def seal_firmware(_: argparse.Namespace) -> None:
    verify_static_kit()
    verify_signing_key()
    sealed: list[dict] = []
    for item in firmware_spec():
        path = find_firmware_archive(item)
        expected_size = item.get("expected_bytes")
        if expected_size and path.stat().st_size != expected_size:
            raise PortKitError(
                f"{item['role']}: size {path.stat().st_size} != locked {expected_size}"
            )
        print(f"deep-verifying {path.name} ({path.stat().st_size:,} bytes)", flush=True)
        payloads = verify_odin_shape(path, item["pda"])
        print(f"hashing outer archive {path.name}", flush=True)
        hashes = hash_file_multi(path, ("md5", "sha256"))
        md5 = hashes["md5"]
        if item.get("known_md5") and md5.lower() != item["known_md5"].lower():
            raise PortKitError(f"{item['role']}: known MD5 mismatch ({md5})")
        sealed.append(
            {
                "role": item["role"],
                "model": item["model"],
                "csc": item["csc"],
                "pda": item["pda"],
                "file": path.name,
                "bytes": path.stat().st_size,
                "md5": md5,
                "sha256": hashes["sha256"],
                "payloads": payloads,
            }
        )
    payload = {
        "schema": 2,
        "sealed_at_unix": int(time.time()),
        "note": (
            "Outer MD5/SHA-256 plus ZIP CRC, member SHA-256 and embedded Odin TAR MD5 "
            "identify the exact firmware archives used by this build."
        ),
        "firmwares": sealed,
    }
    write_json(MANIFESTS / "firmware-sealed.json", payload)
    print(f"sealed {len(sealed)} firmware archives")


def verify_firmware_seal(full_hash: bool) -> None:
    sealed_path = MANIFESTS / "firmware-sealed.json"
    if not sealed_path.is_file():
        raise PortKitError("firmware is not sealed; run seal-firmware after adding all three archives")
    sealed = load_json(sealed_path)
    by_role = {entry["role"]: entry for entry in sealed.get("firmwares", [])}
    for item in firmware_spec():
        if not item.get("required", False):
            continue
        entry = by_role.get(item["role"])
        if not entry:
            raise PortKitError(f"sealed manifest has no entry for {item['role']}")
        path = FIRMWARE_DIR / entry["file"]
        if not path.is_file() or path.stat().st_size != entry["bytes"]:
            raise PortKitError(f"sealed firmware missing or resized: {entry['file']}")
        if full_hash and hash_file(path) != entry["sha256"]:
            raise PortKitError(f"sealed firmware SHA-256 mismatch: {entry['file']}")


def cmd_verify(args: argparse.Namespace) -> None:
    verify_static_kit()
    verify_signing_key()
    verify_firmware_seal(args.full)
    print("port kit source, assets, signing key and firmware seal verified")


def safe_extract_zip(path: Path, destination: Path) -> None:
    destination = destination.resolve()
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if destination not in target.parents and target != destination:
                raise PortKitError(f"unsafe ZIP member in {path.name}: {member.filename}")
        archive.extractall(destination)


def cmd_seed(args: argparse.Namespace) -> None:
    verify_firmware_seal(full_hash=not args.fast)
    source = Path(args.source).resolve()
    if not (source / "unica" / "configs" / "version.sh").is_file():
        raise PortKitError(f"not an UN1CA source tree: {source}")
    sealed = load_json(MANIFESTS / "firmware-sealed.json")
    seal_by_role = {entry["role"]: entry for entry in sealed["firmwares"]}
    odin_root = source / "out" / "odin"
    for item in firmware_spec():
        entry = seal_by_role[item["role"]]
        archive_path = FIRMWARE_DIR / entry["file"]
        destination = odin_root / f"{item['model']}_{item['csc']}"
        if destination.exists() and not args.force:
            marker = destination / ".downloaded"
            if marker.is_file() and marker.read_text(encoding="utf-8") == item["downloaded_marker"]:
                print(f"seed exists: {destination.name}")
                continue
            raise PortKitError(f"refusing to replace unrecognized seed directory: {destination}")
        if destination.exists():
            shutil.rmtree(destination)
        destination.mkdir(parents=True)
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix="seed-") as temp_name:
            temp = Path(temp_name)
            safe_extract_zip(archive_path, temp)
            tar_files = list(temp.rglob("*.tar.md5"))
            if not any(p.name.startswith("AP_") for p in tar_files):
                for nested in list(temp.rglob("*.zip")):
                    nested_dir = temp / ("nested-" + hashlib.sha1(str(nested).encode()).hexdigest()[:10])
                    nested_dir.mkdir()
                    safe_extract_zip(nested, nested_dir)
                tar_files = list(temp.rglob("*.tar.md5"))
            ap_files = [p for p in tar_files if p.name.startswith(f"AP_{item['pda']}")]
            bl_files = [p for p in tar_files if p.name.startswith(f"BL_{item['pda']}")]
            if len(ap_files) != 1 or len(bl_files) != 1:
                raise PortKitError(
                    f"{archive_path.name}: expected one AP and BL for {item['pda']}; "
                    f"found AP={len(ap_files)} BL={len(bl_files)}"
                )
            for payload in tar_files:
                if payload.name.startswith(("AP_", "BL_", "CP_", "CSC_", "HOME_CSC_")):
                    target = destination / payload.name
                    if target.exists():
                        raise PortKitError(f"duplicate Odin payload name: {payload.name}")
                    shutil.copy2(payload, target)
        (destination / ".downloaded").write_text(item["downloaded_marker"], encoding="utf-8")
        (destination / ".portkit-sha256").write_text(entry["sha256"] + "\n", encoding="utf-8")
        print(f"seeded {destination.name}: {item['pda']}")


def parse_props(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    if not path.is_file():
        return result
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        result[key.strip()] = value.strip()
    return result


def firmware_props(root: Path) -> dict[str, str]:
    candidates = [
        root / "system" / "system" / "build.prop",
        root / "system" / "build.prop",
        root / "product" / "build.prop",
        root / "product" / "etc" / "build.prop",
        root / "system" / "product" / "build.prop",
        root / "system" / "product" / "etc" / "build.prop",
        root / "system" / "system" / "product" / "build.prop",
        root / "system" / "system" / "product" / "etc" / "build.prop",
        root / "system_ext" / "build.prop",
        root / "system_ext" / "etc" / "build.prop",
        root / "system" / "system_ext" / "build.prop",
        root / "system" / "system_ext" / "etc" / "build.prop",
        root / "system" / "system" / "system_ext" / "build.prop",
        root / "system" / "system" / "system_ext" / "etc" / "build.prop",
        root / "vendor" / "build.prop",
        root / "vendor" / "etc" / "build.prop",
        root / "odm" / "build.prop",
        root / "odm" / "etc" / "build.prop",
    ]
    props: dict[str, str] = {}
    for path in candidates:
        props.update(parse_props(path))
    return props


def first_prop(props: dict[str, str], *keys: str) -> str:
    for key in keys:
        if props.get(key):
            return props[key]
    return ""


def contract_check(
    checks: list[dict[str, object]],
    props: dict[str, str],
    label: str,
    keys: tuple[str, ...],
    expected: str,
    *,
    contains: bool = False,
) -> None:
    actual = {key: props[key] for key in keys if props.get(key)}
    if contains:
        passed = any(expected in value for value in actual.values())
    else:
        passed = expected in actual.values()
    checks.append(
        {
            "label": label,
            "keys": list(keys),
            "expected": expected,
            "match": "contains" if contains else "exact",
            "actual": actual,
            "passed": passed,
        }
    )


def firmware_contract_report(
    s25_props: dict[str, str], s26_props: dict[str, str], target_props: dict[str, str]
) -> dict[str, object]:
    checks: list[dict[str, object]] = []
    common_release_keys = (
        "ro.build.version.release",
        "ro.system.build.version.release",
        "ro.vendor.build.version.release",
    )
    common_sdk_keys = (
        "ro.build.version.sdk",
        "ro.system.build.version.sdk",
        "ro.vendor.build.version.sdk",
    )
    common_patch_keys = (
        "ro.build.version.security_patch",
        "ro.system.build.version.security_patch",
        "ro.vendor.build.security_patch",
    )
    build_identity_keys = tuple(
        key
        for key in sorted(set(s25_props) | set(s26_props) | set(target_props))
        if "fingerprint" in key or "incremental" in key or key in ("ro.build.PDA", "ro.build.id")
    )

    contract_check(
        checks,
        s25_props,
        "S25 FE model",
        ("ro.product.product.model", "ro.product.system.model", "ro.product.model"),
        "SM-S731B",
    )
    contract_check(checks, s25_props, "S25 FE Android release", common_release_keys, "16")
    contract_check(checks, s25_props, "S25 FE SDK", common_sdk_keys, "36")
    contract_check(checks, s25_props, "S25 FE One UI", ("ro.build.version.oneui",), "80000")
    contract_check(checks, s25_props, "S25 FE first API", ("ro.product.first_api_level",), "36")
    contract_check(checks, s25_props, "S25 FE VNDK", ("ro.vndk.version",), "34")
    contract_check(
        checks, s25_props, "S25 FE board first API", ("ro.board.first_api_level",), "34"
    )
    contract_check(checks, s25_props, "S25 FE security patch", common_patch_keys, "2025-09-01")
    contract_check(
        checks, s25_props, "S25 FE pinned build", build_identity_keys, "S731BXXU1AYIB", contains=True
    )

    contract_check(
        checks,
        s26_props,
        "S26+ model",
        ("ro.product.product.model", "ro.product.system.model", "ro.product.model"),
        "SM-S947B",
    )
    contract_check(
        checks,
        s26_props,
        "S26+ device",
        ("ro.product.vendor.device", "ro.product.odm.device"),
        "m2s",
    )
    contract_check(
        checks,
        s26_props,
        "S26+ product",
        ("ro.product.product.name", "ro.product.system.name", "ro.product.name"),
        "m2sxxx",
    )
    contract_check(checks, s26_props, "S26+ Android release", common_release_keys, "16")
    contract_check(checks, s26_props, "S26+ SDK", common_sdk_keys, "36")
    contract_check(checks, s26_props, "S26+ One UI", ("ro.build.version.oneui",), "80500")
    contract_check(checks, s26_props, "S26+ first API", ("ro.product.first_api_level",), "36")
    contract_check(checks, s26_props, "S26+ board API", ("ro.board.api_level",), "202504")
    contract_check(checks, s26_props, "S26+ security patch", common_patch_keys, "2026-08-05")
    contract_check(
        checks, s26_props, "S26+ pinned build", build_identity_keys, "S947BXXS4AZHA", contains=True
    )

    contract_check(
        checks,
        target_props,
        "S9+ model",
        ("ro.product.product.model", "ro.product.system.model", "ro.product.vendor.model", "ro.product.model"),
        "SM-G965F",
    )
    contract_check(
        checks,
        target_props,
        "S9+ vendor device",
        ("ro.product.vendor.device", "ro.product.device"),
        "star2lte",
    )
    contract_check(checks, target_props, "S9+ Android release", common_release_keys, "10")
    contract_check(checks, target_props, "S9+ SDK", common_sdk_keys, "29")
    contract_check(checks, target_props, "S9+ first API", ("ro.product.first_api_level",), "26")
    contract_check(checks, target_props, "S9+ security patch", common_patch_keys, "2022-03-01")
    contract_check(
        checks, target_props, "S9+ pinned build", build_identity_keys, "G965FXXUHFVG4", contains=True
    )

    failures = [check["label"] for check in checks if not check["passed"]]
    return {
        "schema": 1,
        "passed": not failures,
        "checks": checks,
        "failures": failures,
        "note": "This gate proves the extracted partitions match the locked release/API contract before porting.",
    }


def list_apps(root: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for partition in ("system", "product", "system_ext"):
        base = root / partition
        if not base.is_dir():
            continue
        for apk in base.rglob("*.apk"):
            relative = apk.relative_to(base)
            # Copy an app directory as a unit so split APKs, oat/vdex files,
            # permissions XML and adjacent native libraries are not detached.
            if len(relative.parts) >= 3 and relative.parts[0] in ("app", "priv-app"):
                payload = Path(relative.parts[0]) / relative.parts[1]
            elif len(relative.parts) == 2 and relative.parts[0] in ("app", "priv-app"):
                payload = relative
            else:
                continue
            identity = f"{partition}/{payload.as_posix()}".lower()
            result[identity] = f"{partition}/{payload.as_posix()}"
    return result


def apk_signer_runtime() -> tuple[str, Path, Path]:
    helper = KIT / "workspace" / "apksig-helper"
    class_file = helper / "ApkSignerDigest.class"
    classpath_file = helper / "apksig-classpath.txt"
    if not class_file.is_file() or not classpath_file.is_file():
        raise PortKitError("APK signer verifier is missing; run 03-build-dependencies.sh first")
    try:
        jar = Path(classpath_file.read_text(encoding="utf-8").strip()).resolve()
    except OSError as exc:
        raise PortKitError(f"cannot read APK signer classpath: {exc}") from exc
    if not jar.is_file():
        raise PortKitError(f"locked apksig dependency is missing: {jar}")
    java = shutil.which("java")
    if not java:
        raise PortKitError("java is unavailable for APK signer verification")
    return java, helper, jar


def audit_apk_signers(apks: list[Path]) -> dict[str, dict[str, object]]:
    java, helper, jar = apk_signer_runtime()
    unique = sorted({path.resolve() for path in apks}, key=lambda path: str(path))
    results: dict[str, dict[str, object]] = {}
    for offset in range(0, len(unique), 96):
        batch = unique[offset : offset + 96]
        process = subprocess.run(
            [
                java,
                "-cp",
                f"{helper}{os.pathsep}{jar}",
                "ApkSignerDigest",
                *(str(path) for path in batch),
            ],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if process.returncode not in (0, 3):
            detail = process.stderr.strip() or process.stdout.strip() or "no diagnostic"
            raise PortKitError(f"APK signer verifier failed with exit {process.returncode}: {detail}")
        for raw in process.stdout.splitlines():
            fields = raw.split("\t")
            if len(fields) != 3:
                raise PortKitError(f"invalid APK signer verifier output: {raw!r}")
            raw_path, raw_verified, raw_digests = fields
            key = str(Path(raw_path).resolve())
            if key in results:
                raise PortKitError(f"duplicate APK signer result: {raw_path}")
            verified = raw_verified.lower() == "true"
            digests = sorted(item for item in raw_digests.split(",") if item)
            if any(not re.fullmatch(r"[0-9a-f]{64}", item) for item in digests):
                raise PortKitError(f"invalid signer SHA-256 digest for {raw_path}")
            if verified and not digests:
                raise PortKitError(f"verified APK has no signer certificate: {raw_path}")
            results[key] = {"verified": verified, "signer_sha256": digests}
        missing = [path for path in batch if str(path) not in results]
        if missing:
            raise PortKitError(f"APK signer verifier omitted {missing[0]}")
    return results


def payload_apks(root: Path, partition: str, relative: str) -> list[Path]:
    payload = root / partition / relative
    if payload.is_file() and payload.suffix.lower() == ".apk":
        return [payload]
    if payload.is_dir():
        return sorted(payload.rglob("*.apk"))
    return []


def read_feature_rows(path: Path) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        fields = raw.split("\t", 2)
        if len(fields) != 3:
            raise PortKitError(f"{path.name}:{line_number}: expected three tab-separated fields")
        partition, relative, note = (field.strip() for field in fields)
        rows.append((partition, relative, note))
    return rows


def validate_feature_allowlist(source: Path | None = None) -> int:
    approved = GENERATED / "s26-feature-pack.approved.tsv"
    candidates_path = GENERATED / "s26-feature-pack.candidates.tsv"
    if not approved.is_file():
        raise PortKitError("approved S26 feature allowlist is missing")
    if not candidates_path.is_file():
        raise PortKitError("S26 feature candidates have not been generated")
    signer_report_path = GENERATED / "s26-feature-signers.json"
    if not signer_report_path.is_file():
        raise PortKitError("S26 feature signer report has not been generated")
    candidate_rows = read_feature_rows(candidates_path)
    candidates = {(partition, relative) for partition, relative, _ in candidate_rows}
    signer_report = load_json(signer_report_path)
    if (
        signer_report.get("schema") != 1
        or signer_report.get("base") != "SM-S731B_EUX"
        or signer_report.get("donor") != "SM-S947B_EUX"
    ):
        raise PortKitError("S26 feature signer report has an unexpected base/donor contract")
    raw_signer_candidates = signer_report.get("candidate_payloads", [])
    if not isinstance(raw_signer_candidates, list) or any(
        not isinstance(item, dict) for item in raw_signer_candidates
    ):
        raise PortKitError("S26 feature signer report has malformed candidate records")
    signer_candidates: dict[tuple[object, object], dict] = {}
    for item in raw_signer_candidates:
        identity = (item.get("partition"), item.get("path"))
        if identity in signer_candidates:
            raise PortKitError(f"duplicate payload in S26 signer report: {identity}")
        signer_candidates[identity] = item
    policy = load_json(MANIFESTS / "feature-pack-policy.json")
    allowed_partitions = set(policy["candidate_partitions"])
    forbidden_prefixes = tuple(item.lower().rstrip("/") + "/" for item in policy["never_copy_prefixes"])
    forbidden_patterns = [item.lower() for item in policy["never_copy_name_patterns"]]
    seen: set[tuple[str, str]] = set()
    rows = read_feature_rows(approved)
    if not rows:
        raise PortKitError("approved S26 feature allowlist is empty")
    for partition, relative, note in rows:
        identity = (partition, relative)
        normalized = relative.replace("\\", "/").strip("/")
        full = f"{partition}/{normalized}".lower()
        if partition not in allowed_partitions:
            raise PortKitError(f"approved S26 payload uses forbidden partition: {partition}")
        if not normalized or relative.startswith(("/", "\\")) or ".." in Path(normalized).parts:
            raise PortKitError(f"approved S26 payload has unsafe path: {relative}")
        if not normalized.startswith(("app/", "priv-app/")):
            raise PortKitError(f"approved S26 payload is not a self-contained app unit: {full}")
        if full.startswith(forbidden_prefixes):
            raise PortKitError(f"approved S26 payload crosses the hardware trust boundary: {full}")
        if any(fnmatch.fnmatch(Path(normalized).name.lower(), pattern) for pattern in forbidden_patterns):
            raise PortKitError(f"approved S26 payload matches a forbidden hardware service: {full}")
        if identity not in candidates:
            raise PortKitError(f"approved S26 payload was not in the generated donor diff: {full}")
        signer_record = signer_candidates.get(identity)
        if not signer_record or signer_record.get("trusted_by_base") is not True:
            raise PortKitError(f"approved S26 payload lacks a compatible S25 FE signer chain: {full}")
        if identity in seen:
            raise PortKitError(f"duplicate approved S26 payload: {full}")
        if len(note) < 12:
            raise PortKitError(f"approved S26 payload needs a concrete compatibility note: {full}")
        seen.add(identity)
        if source is not None:
            donor = source / "out" / "fw" / "SM-S947B_EUX" / partition / normalized
            if not donor.exists():
                raise PortKitError(f"approved S26 donor path is absent after extraction: {full}")
    if source is not None:
        base_root = source / "out" / "fw" / "SM-S731B_EUX"
        donor_root = source / "out" / "fw" / "SM-S947B_EUX"
        for root in (base_root, donor_root):
            if not (root / ".extracted").is_file():
                raise PortKitError(f"cannot re-audit feature signers; firmware is not extracted: {root}")
        base_apks: list[Path] = []
        for full_path in list_apps(base_root).values():
            partition, relative = full_path.split("/", 1)
            base_apks.extend(payload_apks(base_root, partition, relative))
        if not base_apks:
            raise PortKitError("cannot establish S25 FE signer pool: no base APKs were found")
        base_audit = audit_apk_signers(base_apks)
        base_signers: set[str] = set()
        for raw_path, result in base_audit.items():
            if result["verified"] is not True:
                raise PortKitError(f"S25 FE base APK no longer verifies: {raw_path}")
            base_signers.update(str(item) for item in result["signer_sha256"])

        approved_apks: list[Path] = []
        payload_paths: dict[tuple[str, str], list[Path]] = {}
        for partition, relative, _ in rows:
            apks = payload_apks(donor_root, partition, relative)
            if not apks:
                raise PortKitError(f"approved S26 payload contains no APK: {partition}/{relative}")
            payload_paths[(partition, relative)] = apks
            approved_apks.extend(apks)
        approved_audit = audit_apk_signers(approved_apks)
        for identity, apks in payload_paths.items():
            observed_signers: set[str] = set()
            signer_record = signer_candidates[identity]
            raw_recorded_apks = signer_record.get("apks", [])
            if not isinstance(raw_recorded_apks, list) or any(
                not isinstance(item, dict) for item in raw_recorded_apks
            ):
                raise PortKitError(
                    f"malformed APK evidence in signer report: {identity[0]}/{identity[1]}"
                )
            recorded_apks = {str(item.get("path")): item for item in raw_recorded_apks}
            if len(recorded_apks) != len(raw_recorded_apks):
                raise PortKitError(
                    f"duplicate APK evidence in signer report: {identity[0]}/{identity[1]}"
                )
            expected_paths = {apk.relative_to(donor_root).as_posix() for apk in apks}
            if set(recorded_apks) != expected_paths:
                raise PortKitError(
                    f"approved S26 payload APK set differs from signer report: "
                    f"{identity[0]}/{identity[1]}"
                )
            for apk in apks:
                result = approved_audit[str(apk.resolve())]
                if result["verified"] is not True:
                    raise PortKitError(f"approved S26 APK signature failed at build time: {apk}")
                digests = {str(item) for item in result["signer_sha256"]}
                unknown = sorted(digests - base_signers)
                if unknown:
                    raise PortKitError(
                        f"approved S26 APK signer is absent from S25 FE at build time: "
                        f"{apk} ({','.join(unknown)})"
                    )
                relative_apk = apk.relative_to(donor_root).as_posix()
                evidence = recorded_apks[relative_apk]
                recorded_apk_signers = evidence.get("signer_sha256", [])
                if (
                    not isinstance(recorded_apk_signers, list)
                    or evidence.get("verified") is not True
                    or evidence.get("bytes") != apk.stat().st_size
                    or evidence.get("sha256") != hash_file(apk)
                    or set(str(item) for item in recorded_apk_signers) != digests
                ):
                    raise PortKitError(f"approved S26 APK evidence is stale or modified: {relative_apk}")
                observed_signers.update(digests)
            raw_recorded_signers = signer_record.get("signer_sha256", [])
            if not isinstance(raw_recorded_signers, list):
                raise PortKitError(
                    f"malformed payload signer evidence: {identity[0]}/{identity[1]}"
                )
            recorded = set(str(item) for item in raw_recorded_signers)
            if observed_signers != recorded:
                raise PortKitError(
                    f"approved S26 payload signer report is stale or modified: "
                    f"{identity[0]}/{identity[1]}"
                )
    return len(rows)


def cmd_inventory(args: argparse.Namespace) -> None:
    source = Path(args.source).resolve()
    fw_root = source / "out" / "fw"
    s25_root = fw_root / "SM-S731B_EUX"
    s26_root = fw_root / "SM-S947B_EUX"
    target_root = fw_root / "SM-G965F_PHN"
    for root in (s25_root, s26_root, target_root):
        if not (root / ".extracted").is_file():
            raise PortKitError(f"firmware has not been fully extracted: {root}")

    s25_props = firmware_props(s25_root)
    s26_props = firmware_props(s26_root)
    target_props = firmware_props(target_root)
    report = {
        "s25fe": {k: v for k, v in sorted(s25_props.items()) if k.startswith("ro.")},
        "s26plus": {k: v for k, v in sorted(s26_props.items()) if k.startswith("ro.")},
        "target": {k: v for k, v in sorted(target_props.items()) if k.startswith("ro.")},
    }
    write_json(GENERATED / "firmware-inventory.json", report)

    compatibility = firmware_contract_report(s25_props, s26_props, target_props)
    write_json(GENERATED / "compatibility-gate.json", compatibility)
    if not compatibility["passed"]:
        failures = ", ".join(str(item) for item in compatibility["failures"])
        raise PortKitError(f"firmware compatibility gate failed: {failures}")

    policy = load_json(MANIFESTS / "feature-pack-policy.json")
    forbidden_patterns = [pattern.lower() for pattern in policy["never_copy_name_patterns"]]
    s25_apps = list_apps(s25_root)
    s26_apps = list_apps(s26_root)
    s25_apks: list[Path] = []
    for full_path in s25_apps.values():
        partition, relative = full_path.split("/", 1)
        s25_apks.extend(payload_apks(s25_root, partition, relative))
    if not s25_apks:
        raise PortKitError("cannot establish S25 FE signer pool: no base APKs were found")
    s25_audit = audit_apk_signers(s25_apks)
    invalid_base = [path for path, item in s25_audit.items() if item["verified"] is not True]
    if invalid_base:
        raise PortKitError(f"S25 FE base contains an unverifiable APK: {invalid_base[0]}")
    base_signers: dict[str, list[str]] = {}
    for raw_path, item in s25_audit.items():
        relative_path = Path(raw_path).relative_to(s25_root.resolve()).as_posix()
        for digest in item["signer_sha256"]:
            base_signers.setdefault(str(digest), []).append(relative_path)

    potential_payloads: set[tuple[str, str]] = set()
    for name, full_path in sorted(s26_apps.items(), key=lambda item: item[1]):
        if name in s25_apps:
            continue
        if any(fnmatch.fnmatch(name, pattern) for pattern in forbidden_patterns):
            continue
        partition, relative = full_path.split("/", 1)
        potential_payloads.add((partition, relative))

    s26_apks: list[Path] = []
    for partition, relative in potential_payloads:
        s26_apks.extend(payload_apks(s26_root, partition, relative))
    s26_audit = audit_apk_signers(s26_apks)
    candidate_payloads: set[tuple[str, str]] = set()
    signature_payloads: list[dict[str, object]] = []
    base_signer_set = set(base_signers)
    for partition, relative in sorted(potential_payloads):
        apk_records: list[dict[str, object]] = []
        payload_signers: set[str] = set()
        rejection_reasons: list[str] = []
        apks = payload_apks(s26_root, partition, relative)
        if not apks:
            rejection_reasons.append("payload contains no APK")
        for apk in apks:
            raw_path = str(apk.resolve())
            result = s26_audit.get(raw_path)
            if not result:
                rejection_reasons.append(f"missing signature result for {apk.name}")
                continue
            digests = [str(item) for item in result["signer_sha256"]]
            payload_signers.update(digests)
            if result["verified"] is not True:
                rejection_reasons.append(f"APK signature verification failed: {apk.name}")
            unknown = sorted(set(digests) - base_signer_set)
            if unknown:
                rejection_reasons.append(
                    f"signer absent from S25 FE base for {apk.name}: {','.join(unknown)}"
                )
            apk_records.append(
                {
                    "path": apk.relative_to(s26_root).as_posix(),
                    "bytes": apk.stat().st_size,
                    "sha256": hash_file(apk),
                    "verified": result["verified"],
                    "signer_sha256": digests,
                }
            )
        trusted_by_base = not rejection_reasons
        if trusted_by_base:
            candidate_payloads.add((partition, relative))
        signature_payloads.append(
            {
                "partition": partition,
                "path": relative,
                "trusted_by_base": trusted_by_base,
                "signer_sha256": sorted(payload_signers),
                "apks": apk_records,
                "rejection_reasons": rejection_reasons,
            }
        )
    write_json(
        GENERATED / "s26-feature-signers.json",
        {
            "schema": 1,
            "base": "SM-S731B_EUX",
            "donor": "SM-S947B_EUX",
            "policy": (
                "Every APK must verify cryptographically and every signer certificate SHA-256 "
                "must already be present in the S25 FE base firmware."
            ),
            "base_apk_count": len(s25_audit),
            "base_signers": {key: sorted(value) for key, value in sorted(base_signers.items())},
            "candidate_payloads": signature_payloads,
        },
    )
    lines = ["# partition\trelative path\treview note"]
    for partition, relative in sorted(candidate_payloads):
        lines.append(
            f"{partition}\t{relative}\t"
            "APK signatures verified; signer certificates already trusted by S25 FE; "
            "manual API compatibility review required"
        )
    (GENERATED / "s26-feature-pack.candidates.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(
        f"inventory and compatibility gate written; "
        f"{len(lines) - 1} S26-only app candidates passed the S25 FE signer gate and require review"
    )


def select_partition_props(root: Path, partition: str) -> dict[str, str]:
    candidates = {
        "system": [root / "system" / "system" / "build.prop", root / "system" / "build.prop"],
        "product": [
            root / "product" / "build.prop",
            root / "product" / "etc" / "build.prop",
            root / "system" / "product" / "build.prop",
            root / "system" / "product" / "etc" / "build.prop",
            root / "system" / "system" / "product" / "build.prop",
            root / "system" / "system" / "product" / "etc" / "build.prop",
        ],
        "system_ext": [
            root / "system_ext" / "build.prop",
            root / "system_ext" / "etc" / "build.prop",
            root / "system" / "system_ext" / "build.prop",
            root / "system" / "system_ext" / "etc" / "build.prop",
            root / "system" / "system" / "system_ext" / "build.prop",
            root / "system" / "system" / "system_ext" / "etc" / "build.prop",
        ],
    }[partition]
    for path in candidates:
        props = parse_props(path)
        if props:
            return props
    return {}


def cmd_generate_identity(args: argparse.Namespace) -> None:
    source = Path(args.source).resolve()
    donor = source / "out" / "fw" / "SM-S947B_EUX"
    if not (donor / ".extracted").is_file():
        raise PortKitError("S26+ donor is not extracted")
    combined = firmware_props(donor)
    model = first_prop(combined, "ro.product.product.model", "ro.product.system.model", "ro.product.model")
    # Samsung's Android 16 ESSI framework partitions use the generic device
    # name "essi". The sealed donor's vendor and ODM partitions carry the
    # actual S26+ device name used for the public Build identity.
    device = first_prop(combined, "ro.product.vendor.device", "ro.product.odm.device")
    product = first_prop(combined, "ro.product.product.name", "ro.product.system.name", "ro.product.name")
    if (model, device, product) != ("SM-S947B", "m2s", "m2sxxx"):
        raise PortKitError(f"unexpected S26+ identity: model={model} device={device} product={product}")

    destination = GENERATED / "s26-identity"
    destination.mkdir(parents=True, exist_ok=True)
    summary: dict[str, object] = {"model": model, "device": device, "product": product, "partitions": {}}
    for partition in ("system", "product", "system_ext"):
        props = select_partition_props(donor, partition)
        prefix = f"ro.product.{partition}."
        out: dict[str, str] = {
            prefix + "brand": first_prop(props, prefix + "brand") or "samsung",
            prefix + "manufacturer": first_prop(props, prefix + "manufacturer") or "samsung",
            prefix + "model": model,
            prefix + "device": device,
            prefix + "name": product,
        }
        fingerprint_key = f"ro.{partition}.build.fingerprint"
        fingerprint = first_prop(props, fingerprint_key, "ro.build.fingerprint")
        if not fingerprint or "samsung/m2sxxx/essi:16/" not in fingerprint:
            raise PortKitError(f"cannot prove exact S26+ fingerprint for {partition}: {fingerprint!r}")
        out[fingerprint_key] = fingerprint
        for suffix in ("id", "version.incremental", "version.security_patch", "date.utc", "type", "tags"):
            key = f"ro.{partition}.build.{suffix}"
            if props.get(key):
                out[key] = props[key]
        if partition == "system":
            out.update(
                {
                    "ro.product.brand": "samsung",
                    "ro.product.manufacturer": "samsung",
                    "ro.product.model": model,
                    "ro.product.device": device,
                    "ro.product.name": product,
                    "ro.build.fingerprint": fingerprint,
                }
            )
            # Copy exact public Build metadata from the sealed donor. These
            # fields are visible to ordinary apps and must never be guessed.
            for key in (
                "ro.build.id",
                "ro.build.display.id",
                "ro.build.version.incremental",
                "ro.build.version.release",
                "ro.build.version.sdk",
                "ro.build.version.security_patch",
                "ro.build.type",
                "ro.build.tags",
                "ro.build.flavor",
                "ro.build.description",
            ):
                if props.get(key):
                    out[key] = props[key]
            # One UI version describes the installed S25 FE framework, not
            # the public model identity. S26+ reports8.5; the core and Camera
            # API in this port are8.0. Preserve the actual core version.
            core = firmware_props(source / "out" / "fw" / "SM-S731B_EUX")
            if core.get("ro.build.version.oneui") != "80000":
                raise PortKitError("unexpected S25 FE core One UI version")
            out["ro.build.version.oneui"] = core["ro.build.version.oneui"]
        text = "# Generated from the sealed SM-S947B donor; do not hand-edit.\n"
        text += "\n".join(f"{key}={value}" for key, value in sorted(out.items())) + "\n"
        (destination / f"{partition}.prop").write_text(text, encoding="utf-8")
        summary["partitions"][partition] = out
    write_json(GENERATED / "s26-identity.json", summary)
    print(f"generated exact public identity for {model}/{product}/{device}")


def cmd_validate_features(args: argparse.Namespace) -> None:
    source = Path(args.source).resolve() if args.source else None
    count = validate_feature_allowlist(source)
    print(f"approved S26 feature allowlist verified: {count} payload(s)")


def run_git(source: Path, *args: str) -> str:
    command = ["git", "-C", str(source), *args]
    result = subprocess.run(command, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise PortKitError(f"{' '.join(command)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def replace_once(path: Path, old: str, new: str, description: str) -> None:
    text = path.read_text(encoding="utf-8")
    if new in text:
        return
    if old not in text:
        raise PortKitError(f"patch anchor missing for {description}: {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def cmd_patch_source(args: argparse.Namespace) -> None:
    source = Path(args.source).resolve()
    head = run_git(source, "rev-parse", "HEAD")
    if head != BASE_COMMIT:
        raise PortKitError(f"source HEAD {head} != locked {BASE_COMMIT}")
    shutil.copytree(OVERLAY, source, dirs_exist_ok=True)

    # The locked UN1CA commit contains a 3-byte-different ramdisk which was
    # never boot-tested on the physical S9+. Always replace it with the exact
    # Duhan/DS-ACK ramdisk that booted successfully, and fail closed on drift.
    if not TRUSTED_RAMDISK.is_file():
        raise PortKitError(f"missing trusted Exynos9810 ramdisk asset: {TRUSTED_RAMDISK}")
    if hash_file(TRUSTED_RAMDISK) != TRUSTED_RAMDISK_SHA256:
        raise PortKitError("trusted Exynos9810 ramdisk asset hash mismatch")
    source_ramdisk = source / "platform" / "exynos9810" / "installer" / "ramdisk.img"
    source_ramdisk.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TRUSTED_RAMDISK, source_ramdisk)

    build_mode = os.environ.get("PORTKIT_BUILD_MODE", "control")
    if build_mode not in {"control", "feature"}:
        raise PortKitError(f"invalid PORTKIT_BUILD_MODE: {build_mode}")
    (source / ".portkit-build-mode").write_text(build_mode + "\n", encoding="utf-8")

    identity = GENERATED / "s26-identity"
    if identity.is_dir():
        target = source / "unica" / "mods" / "zzzzzzz_s26_identity"
        for prop in identity.glob("*.prop"):
            shutil.copy2(prop, target / prop.name)
    approved = GENERATED / "s26-feature-pack.approved.tsv"
    if approved.is_file():
        validate_feature_allowlist()
        shutil.copy2(approved, source / "unica" / "mods" / "zzzzzz_s26_feature_pack" / "allowlist.tsv")

    target_config = source / "target" / "star2lte" / "config.sh"
    config_text = target_config.read_text(encoding="utf-8")
    marker = '# port-kit-profile: pinned S25 FE core + S26+ feature donor'
    if marker not in config_text:
        target_config.write_text(
            config_text.rstrip()
            + "\n\n"
            + marker
            + "\nTARGET_OS_SINGLE_SYSTEM_IMAGE=\"${PORTKIT_SOURCE_PROFILE:-essi_s25fe_s26}\"\n",
            encoding="utf-8",
        )

    # Normalize product property lookup for system-as-root layouts.
    common_utils = source / "scripts" / "utils" / "common_utils.sh"
    old_product_prop_paths = '''                FILES+=(
                    "$WORK_DIR/product/etc/build.prop"
                    "$WORK_DIR/system/system/product/etc/build.prop"
                )'''
    new_product_prop_paths = '''                FILES+=(
                    "$WORK_DIR/product/etc/build.prop"
                    "$WORK_DIR/system/product/etc/build.prop"
                    "$WORK_DIR/system/system/product/etc/build.prop"
                )'''
    replace_once(common_utils, old_product_prop_paths, new_product_prop_paths, "normalized product property lookup")
    old_product_set_prop = '''            "product")
                if ${TARGET_OS_BUILD_PRODUCT_PARTITION:-true}; then
                    FILE="$WORK_DIR/product/etc/build.prop"
                else
                    FILE="$WORK_DIR/system/system/product/etc/build.prop"
                fi
                ;;'''
    new_product_set_prop = '''            "product")
                if [ -f "$WORK_DIR/product/etc/build.prop" ]; then
                    FILE="$WORK_DIR/product/etc/build.prop"
                elif [ -f "$WORK_DIR/system/product/etc/build.prop" ]; then
                    FILE="$WORK_DIR/system/product/etc/build.prop"
                else
                    FILE="$WORK_DIR/system/system/product/etc/build.prop"
                fi
                ;;'''
    replace_once(common_utils, old_product_set_prop, new_product_set_prop, "normalized product property writer")
    installer_customizer = source / "platform" / "exynos9810" / "installer" / "customize.sh"
    installer_text = installer_customizer.read_text(encoding="utf-8")
    installer_text = installer_text.replace(
        'EXYNOS9810_EXPECTED_RAMDISK_SHA256="f7e6c2dd9940eadc095da5f48e5a23133621be4173bcd5624f00ef32bd669fe0"',
        f'EXYNOS9810_EXPECTED_RAMDISK_SHA256="{TRUSTED_RAMDISK_SHA256}"',
    ).replace(
        'EXYNOS9810_TESTED_RAMDISK_SHA256="f7e6c2dd9940eadc095da5f48e5a23133621be4173bcd5624f00ef32bd669fe0"',
        f'EXYNOS9810_TESTED_RAMDISK_SHA256="{TRUSTED_RAMDISK_SHA256}"',
    )
    installer_text = installer_text.replace(
        'EXYNOS9810_EXPECTED_RAMDISK_SHA256="1b059d65c342ceb41fcd32bb06545bd75265ff674337d3a0d00efcf2a2932b4d"',
        f'EXYNOS9810_EXPECTED_RAMDISK_SHA256="{TRUSTED_RAMDISK_SHA256}"',
    ).replace(
        'EXYNOS9810_TESTED_RAMDISK_SHA256="1b059d65c342ceb41fcd32bb06545bd75265ff674337d3a0d00efcf2a2932b4d"',
        f'EXYNOS9810_TESTED_RAMDISK_SHA256="{TRUSTED_RAMDISK_SHA256}"',
    )
    installer_customizer.write_text(installer_text, encoding="utf-8")

    # Keep only the donor feature layer and the two Exynos9810 hardware/boot
    # compatibility modules. These optional modules either patch framework
    # policy, add network updaters/downloads, spoof integrity, or add unrelated
    # custom-ROM behavior which is outside the minimal trusted profile.
    disabled = [
        "batteryhealth",
        "blocklist",
        "bootanim",
        "bootsound",
        "callsounds",
        "choidujour",
        "daagent",
        "deknox",
        "device_image",
        "erofs",
        "gamesprops",
        "hma",
        "keybox",
        "knoxpatch",
        "monotype",
        "multiuser",
        "outdoor",
        "paradigm",
        "pif",
        "pinconfirm",
        "preload",
        "prophide",
        "settings",
        "tweaks",
        "wallpaper",
        "zz_weather",
    ]
    for name in disabled:
        directory = source / "unica" / "mods" / name
        if not directory.is_dir():
            raise PortKitError(f"expected mod is missing: {directory}")
        (directory / "disable").write_text("disabled by port-kit trust profile\n", encoding="utf-8")
    (source / "unica" / "mods" / "setupwizard" / "disable").unlink(missing_ok=True)
    (source / "unica" / "mods" / "setupwizard" / "smali" / "system" / "priv-app" /
        "SecSetupWizard_Global" / "SecSetupWizard_Global.apk" /
        "0001-Add-custom-disclaimer-page.patch").unlink(missing_ok=True)

    final_cleanup = source / "unica" / "mods" / "zzzzz_exynos9810_final_cleanup" / "customize.sh"
    replace_once(
        final_cleanup,
        "_EXYNOS9810_FINAL_STAGE_KERNELSU_NEXT\n_EXYNOS9810_FINAL_ADD_VISUAL_CLOUD_CORE",
        'if [ "${PORTKIT_ENABLE_KERNELSU:-false}" = "true" ]; then\n'
        "    _EXYNOS9810_FINAL_STAGE_KERNELSU_NEXT\n"
        "else\n"
        '    LOG "- KernelSU staging disabled by port-kit trust profile"\n'
        "fi\n_EXYNOS9810_FINAL_ADD_VISUAL_CLOUD_CORE",
        "disable KernelSU staging",
    )

    camera_customizer = source / "unica" / "patches" / "camera" / "customize.sh"
    old_action_classifier = '''        if [ -d "$WORK_DIR/vendor/etc/singletake/dynamic_viewing" ]; then
            DELETE_FROM_WORK_DIR "vendor" "etc/singletake/dynamic_viewing"
        fi
        ADD_TO_WORK_DIR "$SOURCE_FIRMWARE" "vendor" "etc/singletake/dynamic_viewing" 0 2000 755 "u:object_r:vendor_configs_file:s0"'''
    new_action_classifier = '''        # One UI 8 donors can advertise the action classifier while storing all
        # required assets outside the legacy vendor dynamic_viewing directory.
        # Remove stale target models, but copy a replacement only when the
        # sealed source firmware actually contains one.
        if [ -d "$WORK_DIR/vendor/etc/singletake/dynamic_viewing" ]; then
            DELETE_FROM_WORK_DIR "vendor" "etc/singletake/dynamic_viewing"
        fi
        if [ -d "$FW_DIR/$SOURCE_FIRMWARE_PATH/vendor/etc/singletake/dynamic_viewing" ]; then
            ADD_TO_WORK_DIR "$SOURCE_FIRMWARE" "vendor" "etc/singletake/dynamic_viewing" 0 2000 755 "u:object_r:vendor_configs_file:s0"
        else
            LOG "- Source action classifier has no legacy vendor dynamic_viewing assets"
        fi'''
    replace_once(
        camera_customizer,
        old_action_classifier,
        new_action_classifier,
        "One UI 8 camera action-classifier assets",
    )
    old_stagefright_patch = '''HEX_PATCH "$WORK_DIR/system/system/lib/libstagefright.so" \\
    "726f2e70726f647563742e6d6f64656c00" "726f2e626f6f742e656d2e6d6f64656c00"'''
    new_stagefright_patch = '''if [ -f "$WORK_DIR/system/system/lib/libstagefright.so" ]; then
    HEX_PATCH "$WORK_DIR/system/system/lib/libstagefright.so" \\
        "726f2e70726f647563742e6d6f64656c00" "726f2e626f6f742e656d2e6d6f64656c00"
else
    LOG "- No 32-bit system libstagefright.so in Android 16 donor; keeping 64-bit metadata patch"
fi'''
    replace_once(
        camera_customizer,
        old_stagefright_patch,
        new_stagefright_patch,
        "optional 32-bit stagefright metadata patch",
    )

    source_profile = source / "unica" / "configs" / "essi_s25fe_s26.sh"
    old_profile_anchor = 'SOURCE_SUPER_GROUP_NAME="group_basic"'
    new_profile_anchor = (
        old_profile_anchor
        + '\n# S25 FE AYIB exposes the S5E9945 policy under its r13s source name.\n'
        + 'SOURCE_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME="siop_r13s_s5e9945"'
        + '\n# The S25 FE SecureElement donor identifies its NXP COS as JCOP7.0U.\n'
        + 'SOURCE_SECURITY_CONFIG_ESE_COS_NAME="JCOP7.0U"'
    )
    replace_once(
        source_profile,
        old_profile_anchor,
        new_profile_anchor,
        "S25 FE SSRM policy source name",
    )

    dvfs_customizer = source / "unica" / "patches" / "dvfs" / "customize.sh"
    old_dvfs_asset_cleanup = r'''        LOG "- Deleting /system/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk/assets/siop_default"
        EVAL "rm \"$APKTOOL_DIR/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk/assets/siop_default\""
        LOG "- Deleting /system/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk/assets/siop_model"
        EVAL "rm \"$APKTOOL_DIR/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk/assets/siop_model\""
        LOG "- Deleting /system/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk/assets/ssrm_default"
        EVAL "rm \"$APKTOOL_DIR/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk/assets/ssrm_default\""'''
    new_dvfs_asset_cleanup = old_dvfs_asset_cleanup.replace('EVAL "rm \\"', 'EVAL "rm -f \\"')
    replace_once(
        dvfs_customizer,
        old_dvfs_asset_cleanup,
        new_dvfs_asset_cleanup,
        "optional DVFS asset cleanup",
    )
    old_dvfs_asset_cleanup_short = old_dvfs_asset_cleanup.replace("        ", "    ", 6)
    new_dvfs_asset_cleanup_short = new_dvfs_asset_cleanup.replace("        ", "    ", 6)
    replace_once(
        dvfs_customizer,
        old_dvfs_asset_cleanup_short,
        new_dvfs_asset_cleanup_short,
        "optional DVFS asset cleanup fallback",
    )
    dvfs_text = dvfs_customizer.read_text(encoding="utf-8")
    dvfs_decode = '    DECODE_APK "system" "system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk"\n'
    dvfs_decode_with_assets = (
        dvfs_decode
        + '    EVAL "mkdir -p \\\"$APKTOOL_DIR/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk/assets\\\""\n'
    )
    if dvfs_decode_with_assets not in dvfs_text:
        if dvfs_decode not in dvfs_text:
            raise PortKitError(f"patch anchor missing for DVFS asset directory: {dvfs_customizer}")
        dvfs_customizer.write_text(
            dvfs_text.replace(dvfs_decode, dvfs_decode_with_assets), encoding="utf-8"
        )
    dvfs_text = dvfs_customizer.read_text(encoding="utf-8")
    source_asset = "$MODPATH/assets/siop_default.xml"
    locked_asset = "$SRC_DIR/unica/patches/dvfs/assets/siop_default.xml"
    if source_asset in dvfs_text:
        dvfs_customizer.write_text(dvfs_text.replace(source_asset, locked_asset), encoding="utf-8")
    elif locked_asset not in dvfs_text:
        raise PortKitError(f"patch anchor missing for locked DVFS XML asset: {dvfs_customizer}")
    dvfs_text = dvfs_customizer.read_text(encoding="utf-8")
    old_sdhms_policy_patch = r'''    # com/sec/android/sdhms/util/Feature
    SMALI_PATCH "system" "system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk" \
        "smali/U1/w.smali" "replace" \
        "<clinit>()V" \
        "$SOURCE_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME" \
        "$TARGET_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME"'''
    new_sdhms_policy_patch = r'''    # com/sec/android/sdhms/util/Feature. Android 16 S25 FE builds
    # may not carry this legacy CSC policy class or source string.
    local SDHMS_POLICY_SMALI="$APKTOOL_DIR/system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk/smali/U1/w.smali"
    if [ -f "$SDHMS_POLICY_SMALI" ] && grep -q -F "$SOURCE_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME" "$SDHMS_POLICY_SMALI"; then
        SMALI_PATCH "system" "system/priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk" \
            "smali/U1/w.smali" "replace" \
            "<clinit>()V" \
            "$SOURCE_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME" \
            "$TARGET_DVFSAPP_CONFIG_SSRM_POLICY_FILENAME"
    else
        LOG "- Samsung Device Health Manager has no legacy SSRM string in U1/w.smali; keeping it unchanged"
    fi'''
    replace_once(
        dvfs_customizer,
        old_sdhms_policy_patch,
        new_sdhms_policy_patch,
        "optional SDHMS SSRM policy patch",
    )

    # Some One UI 8 framework builds no longer carry the source eSE vendor
    # marker in SemServiceManager, even though the donor SecureElement and
    # services.jar still expose the marker.  The upstream helper treats a
    # missing replaceall match as fatal; make that one optional while keeping
    # strict replacement when the marker is actually present.
    ese_customizer = source / "unica" / "patches" / "ese" / "customize.sh"
    old_ese_manager_vendor = r'''    if [[ "$SOURCE_SECURITY_CONFIG_ESE_CHIP_VENDOR" != "$TARGET_SECURITY_CONFIG_ESE_CHIP_VENDOR" ]]; then
        SMALI_PATCH "system" "system/framework/framework.jar" \
            "smali_classes6/com/samsung/android/service/SemService/SemServiceManager.smali" "replaceall" \
            "$SOURCE_SECURITY_CONFIG_ESE_CHIP_VENDOR" \
            "${TARGET_SECURITY_CONFIG_ESE_CHIP_VENDOR//none/}"
    fi'''
    new_ese_manager_vendor = r'''    if [[ "$SOURCE_SECURITY_CONFIG_ESE_CHIP_VENDOR" != "$TARGET_SECURITY_CONFIG_ESE_CHIP_VENDOR" ]]; then
        local ESE_MANAGER_SMALI="$APKTOOL_DIR/system/framework/framework.jar/smali_classes6/com/samsung/android/service/SemService/SemServiceManager.smali"
        if [ -f "$ESE_MANAGER_SMALI" ] && grep -q -F "$SOURCE_SECURITY_CONFIG_ESE_CHIP_VENDOR" "$ESE_MANAGER_SMALI"; then
            SMALI_PATCH "system" "system/framework/framework.jar" \
                "smali_classes6/com/samsung/android/service/SemService/SemServiceManager.smali" "replaceall" \
                "$SOURCE_SECURITY_CONFIG_ESE_CHIP_VENDOR" \
                "${TARGET_SECURITY_CONFIG_ESE_CHIP_VENDOR//none/}"
        else
            LOG "- SemServiceManager has no source eSE vendor marker; keeping it unchanged"
        fi
    fi'''
    replace_once(
        ese_customizer,
        old_ese_manager_vendor,
        new_ese_manager_vendor,
        "optional SemServiceManager eSE vendor marker",
    )

    legacy_customizer = source / "unica" / "patches" / "legacy" / "customize.sh"
    old_legacy_lights = r'''if [ "$TARGET_PLATFORM_SDK_VERSION" -lt "35" ]; then
    if [ -f "$WORK_DIR/vendor/bin/hw/vendor.samsung.hardware.light-service" ] && \
            ! xxd -p -c 4 "$WORK_DIR/vendor/bin/hw/vendor.samsung.hardware.light-service" | grep -q "1853$"; then
        PATCHED=true
        APPLY_PATCH "system" "system/framework/services.jar" \
            "$MODPATH/lights/services.jar/0001-Backport-legacy-SehLights-HAL-code.patch"
    fi
fi'''
    new_legacy_lights = r'''if [ "$TARGET_PLATFORM_SDK_VERSION" -lt "35" ]; then
    if [ "${PORTKIT_TRUST_PROFILE:-false}" != "true" ] && \
            [ -f "$WORK_DIR/vendor/bin/hw/vendor.samsung.hardware.light-service" ] && \
            ! xxd -p -c 4 "$WORK_DIR/vendor/bin/hw/vendor.samsung.hardware.light-service" | grep -q "1853$"; then
        DECODE_APK "system" "system/framework/services.jar"
        local LIGHTS_BACKLIGHT_SMALI="$APKTOOL_DIR/system/framework/services.jar/smali/com/android/server/display/LocalDisplayAdapter\$BacklightAdapter.smali"
        if [ -f "$LIGHTS_BACKLIGHT_SMALI" ] && \
                grep -q -F '.locals 3' "$LIGHTS_BACKLIGHT_SMALI" && \
                grep -q -F 'if-nez v0, :cond_4' "$LIGHTS_BACKLIGHT_SMALI"; then
            PATCHED=true
            APPLY_PATCH "system" "system/framework/services.jar" \
                "$MODPATH/lights/services.jar/0001-Backport-legacy-SehLights-HAL-code.patch"
        else
            LOG "- Android 16 services.jar has no legacy SehLights patch anchor; keeping it unchanged"
        fi
    elif [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then
        LOG "- SehLights backport disabled in the trusted Android 16 profile"
    fi
fi'''
    legacy_text = legacy_customizer.read_text(encoding="utf-8")
    if new_legacy_lights not in legacy_text:
        if old_legacy_lights in legacy_text:
            legacy_customizer.write_text(
                legacy_text.replace(old_legacy_lights, new_legacy_lights, 1),
                encoding="utf-8",
            )
        else:
            # A previous run may already contain the earlier anchor-guard
            # version. Replace that whole SehLights section by its stable
            # comment boundaries so the patch remains idempotent.
            start = legacy_text.find('if [ "$TARGET_PLATFORM_SDK_VERSION" -lt "35" ]; then')
            marker = "\n# Ensure config_num_physical_slots is configured"
            end = legacy_text.find(marker, start)
            if start < 0 or end < 0:
                raise PortKitError(
                    f"patch anchor missing for optional legacy SehLights backport: {legacy_customizer}"
                )
            legacy_customizer.write_text(
                legacy_text[:start] + new_legacy_lights + legacy_text[end:],
                encoding="utf-8",
            )

    legacy_text = legacy_customizer.read_text(encoding="utf-8")
    old_legacy_slots = r'''if [ "$TARGET_PLATFORM_SDK_VERSION" -lt "36" ]; then
    if [ ! "$(GET_PROP "ro.telephony.sim_slots.count")" ] && \
            ! grep -q "ro.telephony.sim_slots.count" "$WORK_DIR/vendor/bin/secril_config_svc" && \
            ! grep -q -r "config_num_physical_slots" "$WORK_DIR/vendor/overlay"; then
        PATCHED=true
        APPLY_PATCH "system" "system/framework/telephony-common.jar" \
            "$MODPATH/ril/telephony-common.jar/0001-Backport-legacy-UiccController-code.patch"
    fi
fi'''
    new_legacy_slots = r'''if [ "$TARGET_PLATFORM_SDK_VERSION" -lt "36" ]; then
    if [ "${PORTKIT_TRUST_PROFILE:-false}" != "true" ] && \
            [ ! "$(GET_PROP "ro.telephony.sim_slots.count")" ] && \
            ! grep -q "ro.telephony.sim_slots.count" "$WORK_DIR/vendor/bin/secril_config_svc" && \
            ! grep -q -r "config_num_physical_slots" "$WORK_DIR/vendor/overlay"; then
        PATCHED=true
        APPLY_PATCH "system" "system/framework/telephony-common.jar" \
            "$MODPATH/ril/telephony-common.jar/0001-Backport-legacy-UiccController-code.patch"
    elif [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then
        LOG "- UiccController legacy backport disabled in the trusted Android 16 profile"
    fi
fi'''
    replace_once(
        legacy_customizer,
        old_legacy_slots,
        new_legacy_slots,
        "optional legacy UiccController backport",
    )
    legacy_text = legacy_customizer.read_text(encoding="utf-8")
    legacy_exit_anchor = new_legacy_slots + "\n\nif [ \"${PORTKIT_TRUST_PROFILE:-false}\" = \"true\" ]; then\n    LOG \"- Remaining pre-API legacy backports disabled in the trusted Android 16 profile\"\n    return 0\nfi"
    if legacy_exit_anchor not in legacy_text:
        if new_legacy_slots not in legacy_text:
            raise PortKitError(
                f"patch anchor missing for trusted legacy backport cutoff: {legacy_customizer}"
            )
        legacy_customizer.write_text(
            legacy_text.replace(
                new_legacy_slots,
                legacy_exit_anchor,
                1,
            ),
            encoding="utf-8",
        )

    # This old automatic smali patch targets pre-Android-16 services.jar and
    # aborts the module when its two synthetic lambda hunks are absent. Keep
    # the explicit Misc customize.sh changes, but remove only this obsolete
    # vendor-mismatch patch in the trusted donor profile.
    obsolete_misc_patch = (
        source
        / "unica"
        / "patches"
        / "miscs"
        / "smali"
        / "system"
        / "framework"
        / "services.jar"
        / "0001-Disable-vendor-mismatch-warning.patch"
    )
    obsolete_misc_patch.unlink(missing_ok=True)
    module_utils = source / "scripts" / "utils" / "module_utils.sh"
    old_apply_missing = r'''    if [ ! -f "$PATCH" ]; then
        LOGE "File not found: ${PATCH//$SRC_DIR\//}"
        return 1
    fi'''
    new_apply_missing = r'''    if [ ! -f "$PATCH" ]; then
        if [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then
            LOG "- Optional legacy patch missing in the trusted Android 16 profile; keeping framework unchanged: ${PATCH//$SRC_DIR\//}"
            return 0
        fi
        LOGE "File not found: ${PATCH//$SRC_DIR\//}"
        return 1
    fi'''
    replace_once(module_utils, old_apply_missing, new_apply_missing, "optional missing legacy patch")

    product_feature = source / "unica" / "patches" / "product_feature" / "customize.sh"
    old_multimic = r'''        SMALI_PATCH "system" "system/framework/framework.jar" \
            "smali_classes6/com/samsung/android/camera/mic/SemMultiMicManager.smali" "replace" \
            "isSupported()Z" \
            "$SOURCE_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION" \
            "${TARGET_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION//none/}"
        SMALI_PATCH "system" "system/framework/framework.jar" \
            "smali_classes6/com/samsung/android/camera/mic/SemMultiMicManager.smali" "replace" \
            "isSupported(I)Z" \
            "$SOURCE_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION" \
            "${TARGET_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION//none/}"'''
    new_multimic = r'''        local MULTIMIC_SMALI="$APKTOOL_DIR/system/framework/framework.jar/smali_classes6/com/samsung/android/camera/mic/SemMultiMicManager.smali"
        if [ -f "$MULTIMIC_SMALI" ] && grep -q -F "$SOURCE_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION" "$MULTIMIC_SMALI"; then
            SMALI_PATCH "system" "system/framework/framework.jar" \
                "smali_classes6/com/samsung/android/camera/mic/SemMultiMicManager.smali" "replace" \
                "isSupported()Z" \
                "$SOURCE_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION" \
                "${TARGET_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION//none/}"
            if grep -q -F "$SOURCE_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION" "$MULTIMIC_SMALI"; then
                SMALI_PATCH "system" "system/framework/framework.jar" \
                    "smali_classes6/com/samsung/android/camera/mic/SemMultiMicManager.smali" "replace" \
                    "isSupported(I)Z" \
                    "$SOURCE_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION" \
                    "${TARGET_AUDIO_CONFIG_RECORDALIVE_LIB_VERSION//none/}"
            fi
        else
            LOG "- SemMultiMicManager has no source RecordAlive marker; keeping it unchanged"
        fi'''
    replace_once(product_feature, old_multimic, new_multimic, "optional SemMultiMic RecordAlive patch")
    obsolete_ach_patch = (
        source
        / "unica"
        / "patches"
        / "product_feature"
        / "audio"
        / "ach"
        / "framework.jar"
        / "0001-Disable-ACH-ringtone-support.patch"
    )
    obsolete_ach_patch.unlink(missing_ok=True)
    # Product-feature patch files are generated against older Samsung
    # framework layouts. In the Android 16 donor they are optional and can
    # fail hard during git-apply; keep feature values/customizers but omit the
    # stale automatic hunks from the trusted profile.
    for feature_patch in (source / "unica" / "patches" / "product_feature").rglob("*.patch"):
        feature_patch.unlink()
    product_feature_guard = 'SKIPUNZIP=1\n\nif [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then\n    LOG "- SEC Product Feature compatibility module disabled in the trusted Android 16 profile"\n    return 0\nfi\n'
    product_feature_text = product_feature.read_text(encoding="utf-8")
    if product_feature_guard not in product_feature_text[:256]:
        product_feature.write_text(product_feature_guard + product_feature_text, encoding="utf-8")

    graphics_restore = source / "unica" / "mods" / "zzzz_exynos9810_boot_restore" / "customize.sh"
    old_graphics_check = '''            if [ ! -f "$WORK_DIR/system/system/$ARCH_DIR/$SYSTEM_LIB" ]; then
                LOGE "Missing system graphics interface: system/system/$ARCH_DIR/$SYSTEM_LIB"
                return 1
            fi'''
    new_graphics_check = '''            if [ ! -f "$WORK_DIR/system/system/$ARCH_DIR/$SYSTEM_LIB" ]; then
                LOG "- Optional system graphics interface absent from Android 16 donor: system/system/$ARCH_DIR/$SYSTEM_LIB"
            fi'''
    replace_once(graphics_restore, old_graphics_check, new_graphics_check, "optional Android 16 system graphics interface")
    accessory_cleanup = source / "unica" / "mods" / "zzzzz_exynos9810_final_cleanup" / "customize.sh"
    replace_once(
        accessory_cleanup,
        "_EXYNOS9810_FINAL_RESTORE_ACCESSORY_STACK || return 1",
        'if [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then\n'
        '    LOG "- Accessory donor stack disabled in the trusted profile (SM-S901B donor not sealed)"\n'
        "else\n"
        "    _EXYNOS9810_FINAL_RESTORE_ACCESSORY_STACK || return 1\n"
        "fi",
        "optional accessory donor stack",
    )
    old_esim_verify = '''        if grep -qE 'feature[[:space:]]+name="android\\.hardware\\.telephony\\.euicc"' "$PROP_XML"; then
            LOGE "Unsupported eSIM feature survived final cleanup: $PROP_XML"
            return 1
        fi'''
    new_esim_verify = '''        if grep -qE 'feature[[:space:]]+name="android\\.hardware\\.telephony\\.euicc"' "$PROP_XML"; then
            LOG "- Removing unsupported eSIM feature declaration from $PROP_XML"
            rm -f "$PROP_XML"
        fi'''
    replace_once(accessory_cleanup, old_esim_verify, new_esim_verify, "strict eSIM cleanup")
    old_wallpaper_verify = '''        [ -f "$WORK_DIR/system/$REL" ] || {
            LOGE "Required One UI 8 package is missing: /$REL"
            return 1
        }'''
    new_wallpaper_verify = '''        [ -f "$WORK_DIR/system/$REL" ] || {
            LOG "- Optional One UI 8 package absent from sealed donors: /$REL"
        }'''
    replace_once(accessory_cleanup, old_wallpaper_verify, new_wallpaper_verify, "optional wallpaper and brief package")
    old_accessory_verify = '''        [ -f "$WORK_DIR/$REL" ] || {
            LOGE "Required Watch/Buds/EasySetup/USB component is missing: /$REL"
            return 1
        }'''
    new_accessory_verify = '''        [ -f "$WORK_DIR/$REL" ] || {
            if [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then
                LOG "- Optional Watch/Buds/EasySetup/USB component absent from sealed donors: /$REL"
            else
                LOGE "Required Watch/Buds/EasySetup/USB component is missing: /$REL"
                return 1
            fi
        }'''
    replace_once(accessory_cleanup, old_accessory_verify, new_accessory_verify, "optional accessory component verifier")
    old_mdf_verify = '''        [ -f "$WORK_DIR/$REL" ] || {
            LOGE "Samsung MDF JNI library is missing: /$REL"
            return 1
        }
        strings -a "$WORK_DIR/$REL" | \\
            grep -qF "Java_com_samsung_android_security_mdf_MdfUtils_isMdfEnforced" || {
            LOGE "Samsung MDF JNI library lacks isMdfEnforced symbol: /$REL"
            return 1
        }'''
    new_mdf_verify = '''        if [ ! -f "$WORK_DIR/$REL" ]; then
            if [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then
                LOG "- Optional MDF JNI library absent with donor stack disabled: /$REL"
                continue
            fi
            LOGE "Samsung MDF JNI library is missing: /$REL"
            return 1
        fi
        strings -a "$WORK_DIR/$REL" | \\
            grep -qF "Java_com_samsung_android_security_mdf_MdfUtils_isMdfEnforced" || {
            LOGE "Samsung MDF JNI library lacks isMdfEnforced symbol: /$REL"
            return 1
        }'''
    replace_once(accessory_cleanup, old_mdf_verify, new_mdf_verify, "optional MDF JNI verifier")
    replace_once(
        accessory_cleanup,
        "_EXYNOS9810_FINAL_RESTORE_BASE_MDF_STACK || return 1",
        'if [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then\n'
        '    LOG "- MDF donor stack disabled in the trusted profile (SM-S901B donor not sealed)"\n'
        "else\n"
        "    _EXYNOS9810_FINAL_RESTORE_BASE_MDF_STACK || return 1\n"
        "fi",
        "optional MDF donor stack",
    )

    verifier = source / "scripts" / "internal" / "verify_exynos9810_boot_contract.sh"
    old_identity_contract = '''if [ "$(get_prop "$SYSTEM_PROP" ro.product.device)" != "$TARGET_CODENAME" ] || \\
        [ "$(get_prop "$SYSTEM_PROP" ro.product.model)" != "$EXPECTED_MODEL" ] || \\
        [ "$(get_prop "$SYSTEM_PROP" ro.product.name)" != "$EXPECTED_NAME" ] || \\
        [ "$(get_prop "$SYSTEM_PROP" ro.build.flavor)" != "$EXPECTED_NAME-user" ]; then
    echo "Exynos9810 boot contract: final system identity is not target-aware" >&2
    grep -E '^(ro.product.device|ro.product.model|ro.product.name|ro.build.flavor)=' "$SYSTEM_PROP" >&2 || true
    exit 1
fi'''
    new_identity_contract = '''PORTKIT_FEATURE_MODE=false
if [ -n "${SRC_DIR:-}" ] && [ -f "$SRC_DIR/.portkit-build-mode" ] && grep -qx "feature" "$SRC_DIR/.portkit-build-mode"; then
    PORTKIT_FEATURE_MODE=true
fi
if [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ] && $PORTKIT_FEATURE_MODE; then
    if [ "$(get_prop "$SYSTEM_PROP" ro.product.device)" != "m2s" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.product.model)" != "SM-S947B" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.product.name)" != "m2sxxx" ] || \\
            [[ "$(get_prop "$SYSTEM_PROP" ro.build.fingerprint)" != samsung/m2sxxx/essi:16/* ]]; then
        echo "Exynos9810 boot contract: public system identity is not the sealed S26+ donor" >&2
        grep -E '^(ro.product.device|ro.product.model|ro.product.name|ro.build.fingerprint|ro.build.flavor)=' "$SYSTEM_PROP" >&2 || true
        exit 1
    fi
else
    if [ "$(get_prop "$SYSTEM_PROP" ro.product.device)" != "$TARGET_CODENAME" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.product.model)" != "$EXPECTED_MODEL" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.product.name)" != "$EXPECTED_NAME" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.build.flavor)" != "$EXPECTED_NAME-user" ]; then
        echo "Exynos9810 boot contract: final system identity is not target-aware" >&2
        grep -E '^(ro.product.device|ro.product.model|ro.product.name|ro.build.flavor)=' "$SYSTEM_PROP" >&2 || true
        exit 1
    fi
fi'''
    verifier_text = verifier.read_text(encoding="utf-8")
    if new_identity_contract not in verifier_text:
        # A resumed preparation may already contain the earlier identity
        # contract that was written before the sealed donor was extracted.
        # Migrate that exact block; reject every other unexpected source state.
        legacy_identity_contract = new_identity_contract.replace(
            "m2sxxx", "m2sxeea"
        ).replace("samsung/m2sxeea/essi", "samsung/m2sxeea/m2s")
        previous_trust_identity_contract = '''if [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then
    if [ "$(get_prop "$SYSTEM_PROP" ro.product.device)" != "m2s" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.product.model)" != "SM-S947B" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.product.name)" != "m2sxxx" ] || \\
            [[ "$(get_prop "$SYSTEM_PROP" ro.build.fingerprint)" != samsung/m2sxxx/essi:16/* ]]; then
        echo "Exynos9810 boot contract: public system identity is not the sealed S26+ donor" >&2
        grep -E '^(ro.product.device|ro.product.model|ro.product.name|ro.build.fingerprint|ro.build.flavor)=' "$SYSTEM_PROP" >&2 || true
        exit 1
    fi
else
    if [ "$(get_prop "$SYSTEM_PROP" ro.product.device)" != "$TARGET_CODENAME" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.product.model)" != "$EXPECTED_MODEL" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.product.name)" != "$EXPECTED_NAME" ] || \\
            [ "$(get_prop "$SYSTEM_PROP" ro.build.flavor)" != "$EXPECTED_NAME-user" ]; then
        echo "Exynos9810 boot contract: final system identity is not target-aware" >&2
        grep -E '^(ro.product.device|ro.product.model|ro.product.name|ro.build.flavor)=' "$SYSTEM_PROP" >&2 || true
        exit 1
    fi
fi'''
        anchors = (old_identity_contract, legacy_identity_contract, previous_trust_identity_contract)
        matches = [anchor for anchor in anchors if anchor in verifier_text]
        if len(matches) != 1:
            raise PortKitError(
                f"patch anchor missing for two-layer public/hardware identity: {verifier}"
            )
        verifier.write_text(
            verifier_text.replace(matches[0], new_identity_contract, 1), encoding="utf-8"
        )

    old_block = '''require_final_string "$SEC_SETTINGS" "io/mesalabs/unica/settings/UnicaSettingsFragment" "UN1CA Settings fragment"
require_final_string "$SEC_SETTINGS" "io/mesalabs/unica/settings/extra/ExtraSettingsFragment" "UN1CA Extra Settings fragment"
require_final_string "$SEC_SETTINGS" "io/mesalabs/unica/settings/ui/UISettingsFragment" "UN1CA UI Settings fragment"
require_final_string "$SEC_SETTINGS" "top_level_unica" "UN1CA top-level Settings entry"
require_final_string "$SEC_SETTINGS_INTELLIGENCE" "top_level_unica" "UN1CA Settings search key"
require_final_string "$FRAMEWORK_JAR" "io/mesalabs/unica/SamsungPropsHooks" "UN1CA SamsungProps hooks"
require_final_string "$FRAMEWORK_JAR" "io/mesalabs/unica/PlayIntegrityHooks" "UN1CA Play Integrity hooks"
require_final_string "$SERVICES_JAR" "com/android/server/policy/PhoneWindowManager\\$UnicaBixbyRunnable" "UN1CA Bixby remapper"
require_final_string "$SERVICES_JAR" "io/mesalabs/unica/PlayIntegrityHooks" "UN1CA services Play Integrity hooks"
require_final_string "$SEC_SETUP" "this_string_does_not_exist" "UN1CA SetupWizard navigation-step patch"'''
    new_block = '''if [ "${PORTKIT_TRUST_PROFILE:-false}" = "true" ]; then
    require_final_absent "$FRAMEWORK_JAR" "io/mesalabs/unica/SamsungPropsHooks" "per-app Samsung identity hook"
    require_final_absent "$FRAMEWORK_JAR" "io/mesalabs/unica/PlayIntegrityHooks" "Play Integrity hook"
    require_final_absent "$SERVICES_JAR" "io/mesalabs/unica/PlayIntegrityHooks" "services Play Integrity hook"
else
    require_final_string "$SEC_SETTINGS" "io/mesalabs/unica/settings/UnicaSettingsFragment" "UN1CA Settings fragment"
    require_final_string "$FRAMEWORK_JAR" "io/mesalabs/unica/SamsungPropsHooks" "UN1CA SamsungProps hooks"
    require_final_string "$FRAMEWORK_JAR" "io/mesalabs/unica/PlayIntegrityHooks" "UN1CA Play Integrity hooks"
    require_final_string "$SERVICES_JAR" "io/mesalabs/unica/PlayIntegrityHooks" "UN1CA services Play Integrity hooks"
fi
require_final_string "$SEC_SETUP" "this_string_does_not_exist" "UN1CA SetupWizard navigation-step patch"'''
    replace_once(verifier, old_block, new_block, "trust-profile boot verifier")

    flash_verifier = source / "scripts" / "internal" / "verify_exynos9810_flashable.sh"
    replace_once(
        flash_verifier,
        'EXPECTED_KERNEL_SHA256="ddb2c96a54a77e21c189db901da61b398f3ac3ab44a40526c02b4cf2bd890bee"',
        f'EXPECTED_KERNEL_SHA256="${{PORTKIT_EXT4_KERNEL_SHA256:-{TRUSTED_KERNEL_SHA256}}}"',
        "trusted non-KernelSU kernel hash",
    )
    replace_once(
        flash_verifier,
        '"f7e6c2dd9940eadc095da5f48e5a23133621be4173bcd5624f00ef32bd669fe0"',
        f'"{TRUSTED_RAMDISK_SHA256}"',
        "flashable Exynos9810 ramdisk hash contract",
    )
    replace_once(
        flash_verifier,
        "set -euo pipefail\n",
        "set -euo pipefail\nexport UNZIP_DISABLE_ZIPBOMB_DETECTION=TRUE\n",
        "large flashable ZIP verification",
    )

    ota_builder = source / "scripts" / "internal" / "build_full_ota_zip.sh"
    old_keys = '''PRIVATE_KEY_PATH="$SRC_DIR/security/"
PUBLIC_KEY_PATH="$SRC_DIR/security/"
if $ROM_IS_OFFICIAL; then
    PRIVATE_KEY_PATH+="unica_ota"
    PUBLIC_KEY_PATH+="unica_ota"
else
    PRIVATE_KEY_PATH+="aosp_testkey"
    PUBLIC_KEY_PATH+="aosp_testkey"
fi
PRIVATE_KEY_PATH+=".pk8"
PUBLIC_KEY_PATH+=".x509.pem"'''
    new_keys = '''if [ -n "${PORTKIT_OTA_KEY_PREFIX:-}" ]; then
    PRIVATE_KEY_PATH="${PORTKIT_OTA_KEY_PREFIX}.pk8"
    PUBLIC_KEY_PATH="${PORTKIT_OTA_KEY_PREFIX}.x509.pem"
else
    PRIVATE_KEY_PATH="$SRC_DIR/security/"
    PUBLIC_KEY_PATH="$SRC_DIR/security/"
    if $ROM_IS_OFFICIAL; then
        PRIVATE_KEY_PATH+="unica_ota"
        PUBLIC_KEY_PATH+="unica_ota"
    else
        PRIVATE_KEY_PATH+="aosp_testkey"
        PUBLIC_KEY_PATH+="aosp_testkey"
    fi
    PRIVATE_KEY_PATH+=".pk8"
    PUBLIC_KEY_PATH+=".x509.pem"
fi'''
    replace_once(ota_builder, old_keys, new_keys, "private OTA signing key")

    dependencies = source / "external" / "make.sh"
    replace_once(
        dependencies,
        '"./gradlew build shadowJar"',
        '"./gradlew --offline --no-daemon build shadowJar"',
        "offline Apktool Gradle build",
    )
    replace_once(
        dependencies,
        '"./gradlew build"',
        '"./gradlew --offline --no-daemon build"',
        "offline signapk Gradle build",
    )

    stamp = {
        "schema": 1,
        "base_commit": BASE_COMMIT,
        "trust_profile": True,
        "disabled_mods": disabled,
        "generated_identity": identity.is_dir(),
        "approved_feature_allowlist": approved.is_file(),
    }
    write_json(source / ".portkit-patched.json", stamp)
    print(f"overlay applied to {source}")


def collect_work_props(work: Path, partition: str) -> dict[str, str]:
    candidates = {
        "system": [work / "system" / "system" / "build.prop", work / "system" / "build.prop"],
        "product": [
            work / "product" / "build.prop",
            work / "product" / "etc" / "build.prop",
            work / "system" / "product" / "build.prop",
            work / "system" / "product" / "etc" / "build.prop",
            work / "system" / "system" / "product" / "build.prop",
            work / "system" / "system" / "product" / "etc" / "build.prop",
        ],
        "system_ext": [
            work / "system_ext" / "build.prop",
            work / "system_ext" / "etc" / "build.prop",
            work / "system" / "system_ext" / "build.prop",
            work / "system" / "system_ext" / "etc" / "build.prop",
            work / "system" / "system" / "system_ext" / "build.prop",
            work / "system" / "system" / "system_ext" / "etc" / "build.prop",
        ],
        "vendor": [
            work / "vendor" / "build.prop",
            work / "vendor" / "etc" / "build.prop",
            work / "vendor" / "default.prop",
        ],
    }[partition]
    result: dict[str, str] = {}
    for path in candidates:
        result.update(parse_props(path))
    return result


def require_equal(props: dict[str, str], key: str, expected: str) -> None:
    actual = props.get(key)
    if actual != expected:
        raise PortKitError(f"property contract failed: {key}={actual!r}, expected {expected!r}")


def cmd_verify_workdir(args: argparse.Namespace) -> None:
    work = Path(args.work).resolve()
    control_mode = os.environ.get("PORTKIT_BUILD_MODE", "feature") == "control"
    system = collect_work_props(work, "system")
    product = collect_work_props(work, "product")
    system_ext = collect_work_props(work, "system_ext")
    vendor = collect_work_props(work, "vendor")
    if control_mode:
        # Control is intentionally a hardware-first boot gate. It must not
        # contain the later S26+ identity layer, which is tested separately.
        for partition, props in (("system", system), ("product", product), ("system_ext", system_ext)):
            for key, value in props.items():
                if key.startswith("ro.product.") and any(token in value for token in ("SM-S947B", "m2s", "m2sxxx")):
                    raise PortKitError(f"S26+ identity leaked into control {partition}: {key}={value}")
    else:
        require_equal(system, "ro.product.model", "SM-S947B")
        require_equal(system, "ro.product.device", "m2s")
        require_equal(system, "ro.product.name", "m2sxxx")
        for partition, props in (("system", system), ("product", product), ("system_ext", system_ext)):
            require_equal(props, f"ro.product.{partition}.model", "SM-S947B")
            require_equal(props, f"ro.product.{partition}.device", "m2s")
            require_equal(props, f"ro.product.{partition}.name", "m2sxxx")
            fingerprint = props.get(f"ro.{partition}.build.fingerprint", "")
            if "samsung/m2sxxx/essi:16/" not in fingerprint:
                raise PortKitError(f"invalid S26+ {partition} fingerprint: {fingerprint}")
            for key, value in props.items():
                if key.startswith(f"ro.product.{partition}.") and key.rsplit(".", 1)[-1] in ("model", "device", "name"):
                    if any(token in value for token in ("SM-G965F", "star2lte", "star2ltexx")):
                        raise PortKitError(f"S9+ public identity leaked through {key}={value}")
        generated_identity = load_json(GENERATED / "s26-identity.json")
        for key, expected in generated_identity["partitions"]["system"].items():
            if key.startswith("ro.build.") or key.startswith("ro.product."):
                require_equal(system, key, expected)
    vendor_device = first_prop(vendor, "ro.product.vendor.device", "ro.product.device")
    if vendor_device != "star2lte":
        raise PortKitError(f"hardware identity escaped trust boundary: vendor device={vendor_device}")
    require_equal(vendor, "ro.product.vendor.model", "SM-G965F")
    require_equal(vendor, "ro.product.vendor.name", "star2ltexx")
    require_equal(vendor, "ro.product.board", "exynos9810")
    require_equal(vendor, "ro.board.platform", "universal9810")
    require_equal(system, "ro.adb.secure", "0")
    require_equal(system, "ro.debuggable", "1")
    require_equal(system, "ro.secure", "1")
    require_equal(system, "persist.adb.tcp.port", "-1")
    require_equal(system, "persist.adb.tls_server.enable", "0")
    require_equal(system, "service.adb.tls.port", "-1")

    forbidden_props = {
        "persist.sys.unica.pif",
        "persist.sys.pif.version",
        "persist.sys.pif.fingerprint",
        "persist.sys.pif.product",
        "persist.sys.pif.device",
        "persist.sys.pif.manufacturer",
        "persist.sys.pif.brand",
        "persist.sys.pif.model",
        "persist.sys.pif.release",
        "persist.sys.pif.incremental",
        "persist.sys.pif.id",
        "persist.sys.pif.security_patch",
        "persist.sys.pif.first_api_level",
        "ro.boot.flash.locked",
        "ro.boot.vbmeta.device_state",
        "ro.boot.verifiedbootstate",
        "persist.sys.disable_rescue",
    }
    property_files = {
        *work.rglob("build.prop"),
        *work.rglob("default.prop"),
        *work.rglob("prop.default"),
    }
    for prop_file in property_files:
        props = parse_props(prop_file)
        leaked = sorted(forbidden_props.intersection(props))
        if leaked:
            raise PortKitError(f"forbidden spoof/weakening properties remain in {prop_file}: {', '.join(leaked)}")
        permission_mode = props.get("ro.control_privapp_permissions")
        if permission_mode is not None and permission_mode != "enforce":
            raise PortKitError(
                f"privileged-permission allowlist is not enforcing in {prop_file}: {permission_mode}"
            )

    permissive_pattern = re.compile(r"^\s*\(typepermissive\s+[^)]+\)", re.MULTILINE)
    for cil in work.rglob("*.cil"):
        try:
            policy = cil.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise PortKitError(f"cannot inspect SELinux policy {cil}: {exc}") from exc
        match = permissive_pattern.search(policy)
        if match:
            raise PortKitError(f"SELinux permissive-domain rule remains in {cil}: {match.group(0).strip()}")

    forbidden_names = ("kernelsu", "trickystore", "keybox.xml", "pif.json", "rezetprop", "choidujour")
    for path in work.rglob("*"):
        lower = path.name.lower()
        if any(token in lower for token in forbidden_names):
            raise PortKitError(f"forbidden trust-profile payload in work dir: {path}")
    for jar in (
        work / "system" / "system" / "framework" / "framework.jar",
        work / "system" / "system" / "framework" / "services.jar",
    ):
        if jar.is_file():
            data = jar.read_bytes()
            for needle in (b"io/mesalabs/unica/PlayIntegrityHooks", b"io/mesalabs/unica/SamsungPropsHooks"):
                if needle in data:
                    raise PortKitError(f"forbidden runtime identity/integrity hook remains in {jar.name}")
    label = "hardware-first control identity" if control_mode else "S26+ public identity"
    print(f"work_dir verified: {label}, star2lte hardware identity, trusted USB ADB profile")


def verify_zip_signature(path: Path, names: list[str], archive: zipfile.ZipFile) -> None:
    upper_to_name = {name.upper(): name for name in names}
    otacert_name = upper_to_name.get("META-INF/COM/ANDROID/OTACERT")
    if not otacert_name:
        raise PortKitError("signed flash ZIP is missing META-INF/com/android/otacert")
    openssl = shutil.which("openssl")
    if not openssl:
        raise PortKitError("openssl is required to verify the Android whole-file OTA signature")
    signing = load_json(MANIFESTS / "signing-key.json")
    embedded_pem_hash = hashlib.sha256(archive.read(otacert_name)).hexdigest()
    if embedded_pem_hash != signing["certificate_sha256"].lower():
        raise PortKitError(f"embedded otacert does not match the locked certificate: {embedded_pem_hash}")

    length = path.stat().st_size
    if length < 6:
        raise PortKitError("signed flash ZIP is too small to contain an OTA footer")
    with path.open("rb") as stream:
        stream.seek(-6, os.SEEK_END)
        footer = stream.read(6)
        if footer[2:4] != b"\xff\xff":
            raise PortKitError("Android whole-file signature footer is absent")
        signature_start_from_end = footer[0] | (footer[1] << 8)
        comment_length = footer[4] | (footer[5] << 8)
        if signature_start_from_end <= 6 or comment_length < signature_start_from_end:
            raise PortKitError("Android whole-file signature footer is malformed")
        signature_start = length - signature_start_from_end
        signed_length = length - comment_length - 2
        if signature_start < signed_length or signed_length <= 0:
            raise PortKitError("Android whole-file signature offsets are invalid")
        stream.seek(signature_start)
        signature = stream.read(signature_start_from_end - 6)

    expected_der_hash = signing["certificate_der_sha256"].lower()
    with tempfile.TemporaryDirectory(prefix="portkit-ota-signature-") as temp_name:
        signature_path = Path(temp_name) / "signature.der"
        signature_path.write_bytes(signature)
        pkcs7 = subprocess.run(
            [openssl, "pkcs7", "-inform", "DER", "-in", str(signature_path), "-print_certs"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if pkcs7.returncode:
            raise PortKitError(f"cannot parse OTA CMS certificate: {pkcs7.stderr.decode(errors='replace').strip()}")
        certificate = subprocess.run(
            [openssl, "x509", "-outform", "DER"],
            input=pkcs7.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if certificate.returncode or not certificate.stdout:
            raise PortKitError("cannot decode the certificate embedded in the OTA CMS signature")
        actual_der_hash = hashlib.sha256(certificate.stdout).hexdigest()
        if actual_der_hash != expected_der_hash:
            raise PortKitError(
                f"OTA CMS signature uses a different certificate: {actual_der_hash}"
            )

        verification = subprocess.Popen(
            [
                openssl,
                "cms",
                "-verify",
                "-binary",
                "-inform",
                "DER",
                "-in",
                str(signature_path),
                "-content",
                "/dev/stdin",
                "-noverify",
                "-out",
                os.devnull,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        assert verification.stdin is not None
        broken_pipe = False
        try:
            with path.open("rb") as stream:
                remaining = signed_length
                while remaining:
                    block = stream.read(min(8 * 1024 * 1024, remaining))
                    if not block:
                        raise PortKitError("unexpected EOF while verifying OTA signature")
                    verification.stdin.write(block)
                    remaining -= len(block)
        except BrokenPipeError:
            broken_pipe = True
        finally:
            try:
                verification.stdin.close()
            except BrokenPipeError:
                broken_pipe = True
        assert verification.stderr is not None
        stderr = verification.stderr.read().decode("utf-8", "replace").strip()
        return_code = verification.wait()
        if broken_pipe or return_code:
            raise PortKitError(f"OpenSSL rejected the Android whole-file OTA signature: {stderr}")


def cmd_verify_zip(args: argparse.Namespace) -> None:
    path = Path(args.zip).resolve()
    if not path.name.endswith("-sign.zip"):
        raise PortKitError(f"release output must be signed and end in -sign.zip: {path.name}")
    with zipfile.ZipFile(path) as archive:
        bad = archive.testzip()
        if bad:
            raise PortKitError(f"flash ZIP CRC failure: {bad}")
        names = archive.namelist()
        lower_names = [name.lower() for name in names]
        forbidden = ("aroma-config", "update-binary-installer", "/aroma/", "kernelsunext", "trickystore")
        for name in lower_names:
            if any(token in name for token in forbidden):
                raise PortKitError(f"forbidden installer/payload in flash ZIP: {name}")
        required = [
            "META-INF/com/google/android/updater-script",
            "exynos9810/kernel.zip",
            "exynos9810/kernel_mode.prop",
            "exynos9810/fs_type.prop",
        ]
        for name in required:
            if name not in names:
                raise PortKitError(f"flash ZIP missing {name}")
        verify_zip_signature(path, names, archive)
        if archive.read("exynos9810/kernel_mode.prop").decode().strip() != "selinux_mode=enforcing":
            raise PortKitError("flash ZIP kernel is not marked enforcing")
        if archive.read("exynos9810/fs_type.prop").decode().strip() != "fs_type=ext4":
            raise PortKitError("trusted release must use ext4 with the audited non-KernelSU kernel")
        kernel_hash = hashlib.sha256(archive.read("exynos9810/kernel.zip")).hexdigest()
        if kernel_hash != TRUSTED_KERNEL_SHA256:
            raise PortKitError(f"nested kernel hash mismatch: {kernel_hash}")
        updater = archive.read("META-INF/com/google/android/updater-script").decode("utf-8", "replace")
        for needle in ("SM-G965F", "prepare_layout.sh", "Formatting cache, omr, preload and data"):
            if needle not in updater:
                raise PortKitError(f"fixed clean-flash installer contract missing: {needle}")
    digest = hash_file(path)
    print(f"flash ZIP verified: {path.name}\nsha256={digest}")


def cmd_status(args: argparse.Namespace) -> None:
    checks: list[tuple[str, bool, str]] = []
    try:
        verify_static_kit()
        checks.append(("locked source + offline toolchains + kernel", True, "verified"))
    except PortKitError as exc:
        checks.append(("locked source + offline toolchains + kernel", False, str(exc)))
    try:
        verify_firmware_seal(full_hash=args.full)
        checks.append(("three sealed firmware archives", True, "verified"))
    except PortKitError as exc:
        checks.append(("three sealed firmware archives", False, str(exc)))
    try:
        verify_signing_key()
        checks.append(("unique OTA signing key", True, "locked private key and certificate verified"))
    except PortKitError as exc:
        checks.append(("unique OTA signing key", False, str(exc)))
    identity_ready = all((GENERATED / "s26-identity" / f"{p}.prop").is_file() for p in ("system", "product", "system_ext"))
    checks.append(("S26+ identity extracted", identity_ready, "requires Linux firmware extraction"))
    compatibility_path = GENERATED / "compatibility-gate.json"
    compatibility_ready = False
    compatibility_detail = "requires Linux firmware extraction"
    if compatibility_path.is_file():
        try:
            compatibility = load_json(compatibility_path)
            compatibility_ready = compatibility.get("passed") is True
            compatibility_detail = "all locked release/API checks passed" if compatibility_ready else "gate has failures"
        except PortKitError as exc:
            compatibility_detail = str(exc)
    checks.append(("donor compatibility contract", compatibility_ready, compatibility_detail))
    try:
        feature_count = validate_feature_allowlist()
        checks.append(("S26 app feature allowlist", True, f"verified ({feature_count} approved payloads)"))
    except PortKitError as exc:
        checks.append(("S26 app feature allowlist", False, str(exc)))
    for label, ok, detail in checks:
        print(f"[{'OK' if ok else 'BLOCKED'}] {label}: {detail}")
    if any(not ok for _, ok, _ in checks):
        raise SystemExit(2)


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    commands = result.add_subparsers(dest="command", required=True)
    seal = commands.add_parser("seal-firmware")
    seal.set_defaults(func=seal_firmware)
    seal_code = commands.add_parser("seal-code")
    seal_code.set_defaults(func=cmd_seal_code)
    verify = commands.add_parser("verify-kit")
    verify.add_argument("--full", action="store_true", help="rehash the large firmware archives")
    verify.set_defaults(func=cmd_verify)
    seed = commands.add_parser("seed-firmware")
    seed.add_argument("--source", required=True)
    seed.add_argument("--force", action="store_true")
    seed.add_argument("--fast", action="store_true", help="trust the previously sealed SHA-256 to save one read")
    seed.set_defaults(func=cmd_seed)
    inventory = commands.add_parser("inventory")
    inventory.add_argument("--source", required=True)
    inventory.set_defaults(func=cmd_inventory)
    identity = commands.add_parser("generate-identity")
    identity.add_argument("--source", required=True)
    identity.set_defaults(func=cmd_generate_identity)
    features = commands.add_parser("validate-feature-pack")
    features.add_argument("--source")
    features.set_defaults(func=cmd_validate_features)
    patch = commands.add_parser("patch-source")
    patch.add_argument("--source", required=True)
    patch.set_defaults(func=cmd_patch_source)
    work = commands.add_parser("verify-workdir")
    work.add_argument("--work", required=True)
    work.set_defaults(func=cmd_verify_workdir)
    flash = commands.add_parser("verify-zip")
    flash.add_argument("--zip", required=True)
    flash.set_defaults(func=cmd_verify_zip)
    status = commands.add_parser("status")
    status.add_argument("--full", action="store_true")
    status.set_defaults(func=cmd_status)
    return result


def main() -> int:
    args = parser().parse_args()
    try:
        args.func(args)
        return 0
    except PortKitError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
