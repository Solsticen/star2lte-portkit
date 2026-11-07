#!/usr/bin/env python3
"""Keep Android's Wi-Fi Direct callback registered on legacy Samsung HIDL.

The Samsung Android 16 service registers a second standard HIDL callback from
setupIface(). Exynos9810's legacy supplicant retains only the last callback,
and Samsung's replacement callback has an empty onDeviceFound() method. Patch
only that call and leave the separate Samsung vendor callback intact.
"""

from __future__ import annotations

import hashlib
import struct
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path


EXPECTED_INPUT_SHA256 = "79f61016b69b134eba4248876e686fed62ec44dc37ba378650580cbb71af22cc"
EXPECTED_PATCHED_SHA256 = "7470afeb8656647bc7329478101b86b3c57b8222934fcc59a0d64a6f49adcf5f"

TARGET_CLASS = (
    "Lcom/samsung/android/server/wifi/p2p/"
    "SemSupplicantP2pIfaceHalHidlImpl;"
)
CALLBACK_CLASS = (
    "Lcom/samsung/wifi/x/android/hardware/wifi/supplicant/V1_0/"
    "ISupplicantP2pIfaceCallback;"
)
CALLBACK_IMPL_CLASS = (
    "Lcom/samsung/android/server/wifi/p2p/"
    "SemSupplicantP2pIfaceCallbackHidlImpl;"
)
STANDARD_PLUS_CLASS = "Lcom/samsung/android/server/wifi/stdp/StandardPlusService;"
STANDARD_PLUS_IMPL_CLASS = (
    "Lcom/samsung/android/server/wifi/stdp/StandardPlusServiceImpl;"
)
SYSTEM_SERVICE_CLASS = "Lcom/android/server/SystemService;"
CONTEXT_CLASS = "Landroid/content/Context;"


class DexError(RuntimeError):
    pass


def u16(data: bytes | bytearray, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def u32(data: bytes | bytearray, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def uleb128(data: bytes | bytearray, offset: int) -> tuple[int, int]:
    value = 0
    for shift in range(0, 35, 7):
        if offset >= len(data):
            raise DexError("truncated ULEB128 value")
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset
    raise DexError("invalid ULEB128 value")


class Dex:
    def __init__(self, data: bytes):
        if not data.startswith(b"dex\n") or len(data) < 112:
            raise DexError("classes.dex has an invalid header")
        if u32(data, 32) != len(data):
            raise DexError("classes.dex file_size does not match the payload")
        self.data = data
        self.string_count, self.string_off = u32(data, 56), u32(data, 60)
        self.type_count, self.type_off = u32(data, 64), u32(data, 68)
        self.proto_count, self.proto_off = u32(data, 72), u32(data, 76)
        self.field_count, self.field_off = u32(data, 80), u32(data, 84)
        self.method_count, self.method_off = u32(data, 88), u32(data, 92)
        self.class_count, self.class_off = u32(data, 96), u32(data, 100)
        self._check_table(self.string_off, self.string_count, 4, "string_ids")
        self._check_table(self.type_off, self.type_count, 4, "type_ids")
        self._check_table(self.proto_off, self.proto_count, 12, "proto_ids")
        self._check_table(self.field_off, self.field_count, 8, "field_ids")
        self._check_table(self.method_off, self.method_count, 8, "method_ids")
        self._check_table(self.class_off, self.class_count, 32, "class_defs")
        self.strings = [self._read_string(i) for i in range(self.string_count)]
        self.types = [self.strings[u32(data, self.type_off + i * 4)] for i in range(self.type_count)]

    def _check_table(self, offset: int, count: int, width: int, name: str) -> None:
        if offset < 0 or count < 0 or offset + count * width > len(self.data):
            raise DexError(f"{name} table is outside classes.dex")

    def _read_string(self, index: int) -> str:
        if index >= self.string_count:
            raise DexError(f"invalid string index {index}")
        offset = u32(self.data, self.string_off + index * 4)
        _, offset = uleb128(self.data, offset)
        end = self.data.find(b"\0", offset)
        if end < 0:
            raise DexError(f"unterminated string at index {index}")
        try:
            return self.data[offset:end].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise DexError(f"unsupported MUTF-8 string at index {index}") from exc

    def proto(self, index: int) -> tuple[str, tuple[str, ...]]:
        if index >= self.proto_count:
            raise DexError(f"invalid proto index {index}")
        offset = self.proto_off + index * 12
        return_type = self.types[u32(self.data, offset + 4)]
        parameters_off = u32(self.data, offset + 8)
        if not parameters_off:
            return return_type, ()
        count = u32(self.data, parameters_off)
        self._check_table(parameters_off + 4, count, 2, "proto type_list")
        parameters = tuple(
            self.types[u16(self.data, parameters_off + 4 + i * 2)]
            for i in range(count)
        )
        return return_type, parameters

    def method(self, index: int) -> tuple[str, str, str, tuple[str, ...]]:
        if index >= self.method_count:
            raise DexError(f"invalid method index {index}")
        offset = self.method_off + index * 8
        class_name = self.types[u16(self.data, offset)]
        proto_index = u16(self.data, offset + 2)
        name = self.strings[u32(self.data, offset + 4)]
        return_type, parameters = self.proto(proto_index)
        return class_name, name, return_type, parameters

    def find_method(
        self, class_name: str, name: str, return_type: str, parameters: tuple[str, ...]
    ) -> int:
        matches = [
            index
            for index in range(self.method_count)
            if self.method(index) == (class_name, name, return_type, parameters)
        ]
        if len(matches) != 1:
            raise DexError(
                f"expected one {class_name}->{name}{parameters}{return_type}, found {len(matches)}"
            )
        return matches[0]

    def find_field(self, class_name: str, name: str, field_type: str) -> int:
        matches = []
        for index in range(self.field_count):
            offset = self.field_off + index * 8
            candidate = (
                self.types[u16(self.data, offset)],
                self.strings[u32(self.data, offset + 4)],
                self.types[u16(self.data, offset + 2)],
            )
            if candidate == (class_name, name, field_type):
                matches.append(index)
        if len(matches) != 1:
            raise DexError(
                f"expected one {class_name}->{name}:{field_type}, found {len(matches)}"
            )
        return matches[0]

    def class_methods(self, class_name: str) -> list[tuple[int, int]]:
        class_indexes = [i for i, value in enumerate(self.types) if value == class_name]
        if len(class_indexes) != 1:
            raise DexError(f"expected one type for {class_name}, found {len(class_indexes)}")
        class_index = class_indexes[0]
        definitions = [
            self.class_off + i * 32
            for i in range(self.class_count)
            if u32(self.data, self.class_off + i * 32) == class_index
        ]
        if len(definitions) != 1:
            raise DexError(f"expected one class definition for {class_name}, found {len(definitions)}")
        offset = u32(self.data, definitions[0] + 24)
        if not offset:
            raise DexError(f"{class_name} has no class_data_item")
        sizes = []
        for _ in range(4):
            value, offset = uleb128(self.data, offset)
            sizes.append(value)
        for _ in range(sizes[0] + sizes[1]):
            _, offset = uleb128(self.data, offset)
            _, offset = uleb128(self.data, offset)
        methods: list[tuple[int, int]] = []
        for count in (sizes[2], sizes[3]):
            method_index = 0
            for _ in range(count):
                delta, offset = uleb128(self.data, offset)
                method_index += delta
                _, offset = uleb128(self.data, offset)
                code_off, offset = uleb128(self.data, offset)
                methods.append((method_index, code_off))
        return methods

    def method_code(
        self, class_name: str, name: str, return_type: str, parameters: tuple[str, ...]
    ) -> tuple[int, int]:
        method_index = self.find_method(class_name, name, return_type, parameters)
        offsets = [
            code_off
            for candidate, code_off in self.class_methods(class_name)
            if candidate == method_index
        ]
        if len(offsets) != 1 or not offsets[0]:
            raise DexError(
                f"expected one code item for {class_name}->{name}, found {len(offsets)}"
            )
        return method_index, offsets[0]

    def code_item(self, code_off: int) -> tuple[int, int, int, int, int]:
        if code_off + 16 > len(self.data):
            raise DexError("code item header is outside classes.dex")
        registers_size = u16(self.data, code_off)
        ins_size = u16(self.data, code_off + 2)
        tries_size = u16(self.data, code_off + 6)
        insns_size = u32(self.data, code_off + 12)
        insns_off = code_off + 16
        if insns_off + insns_size * 2 > len(self.data):
            raise DexError("code item instruction stream is outside classes.dex")
        return registers_size, ins_size, tries_size, insns_off, insns_size


def replace_method_body(
    patched: bytearray, dex: Dex, code_off: int, units: list[int], label: str
) -> None:
    _, _, tries_size, insns_off, insns_size = dex.code_item(code_off)
    if tries_size:
        raise DexError(f"refusing to replace {label}: method has {tries_size} try block(s)")
    if len(units) > insns_size:
        raise DexError(
            f"refusing to replace {label}: need {len(units)} code units, have {insns_size}"
        )
    replacement = b"".join(struct.pack("<H", unit) for unit in units)
    replacement += b"\0\0" * (insns_size - len(units))
    patched[insns_off : insns_off + insns_size * 2] = replacement


def patch_dex(data: bytes) -> bytes:
    digest = hashlib.sha256(data).hexdigest()
    if EXPECTED_PATCHED_SHA256 and digest == EXPECTED_PATCHED_SHA256:
        return data
    if digest != EXPECTED_INPUT_SHA256:
        raise DexError(
            "unexpected semwifi-service classes.dex SHA256: "
            f"{digest} (expected {EXPECTED_INPUT_SHA256})"
        )

    dex = Dex(data)
    # The bypass is valid only while Samsung's replacement callback drops
    # device discovery events. Fail closed if the donor implementation changes.
    _, callback_code_off = dex.method_code(
        CALLBACK_IMPL_CLASS,
        "onDeviceFound",
        "V",
        ("[B", "[B", "[B", "Ljava/lang/String;", "S", "B", "I", "[B"),
    )
    _, _, callback_tries, callback_insns_off, callback_insns_size = dex.code_item(
        callback_code_off
    )
    if callback_tries or callback_insns_size != 1 or data[
        callback_insns_off : callback_insns_off + 2
    ] != b"\x0e\x00":
        raise DexError("Samsung onDeviceFound() is no longer an empty return-void method")

    callback_method = dex.find_method(
        TARGET_CLASS, "registerCallback", "Z", (CALLBACK_CLASS,)
    )
    setup_method, code_off = dex.method_code(
        TARGET_CLASS, "setupIface", "Z", ("Ljava/lang/String;",)
    )
    registers_size, ins_size, _, insns_off, insns_size = dex.code_item(code_off)
    p0 = registers_size - ins_size

    matches: list[int] = []
    for unit in range(max(0, insns_size - 3)):
        offset = insns_off + unit * 2
        first = u16(data, offset)
        if first & 0xFF != 0x6E or u16(data, offset + 2) != callback_method:
            continue
        registers = u16(data, offset + 4)
        argument_count = (first >> 12) & 0xF
        fifth_register = (first >> 8) & 0xF
        c, d = registers & 0xF, (registers >> 4) & 0xF
        e, f = (registers >> 8) & 0xF, (registers >> 12) & 0xF
        if (argument_count, fifth_register, c, d, e, f) != (2, 0, p0, 0, 0, 0):
            continue
        if data[offset + 6] != 0x0A or data[offset + 7] != 0x00:
            continue
        matches.append(offset)
    if len(matches) != 1:
        raise DexError(
            "expected one setupIface invoke-virtual {p0, v0} followed by "
            f"move-result v0, found {len(matches)}"
        )

    patched = bytearray(data)
    patched[matches[0] : matches[0] + 8] = bytes.fromhex(
        "1210000000000000"
    )  # const/4 v0, 1; nop; nop; nop

    # semwifi-service.jar is intentionally kept on Samsung's original DEX and
    # skipped by the global apktool rebuild pass. Apply the existing
    # StandardPlus compatibility intent to that same DEX so it is not lost.
    super_constructor = dex.find_method(
        SYSTEM_SERVICE_CLASS, "<init>", "V", (CONTEXT_CLASS,)
    )
    impl_field = dex.find_field(
        STANDARD_PLUS_CLASS, "mImpl", STANDARD_PLUS_IMPL_CLASS
    )
    _, constructor_off = dex.method_code(
        STANDARD_PLUS_CLASS, "<init>", "V", (CONTEXT_CLASS,)
    )
    ctor_registers, ctor_ins, _, _, _ = dex.code_item(constructor_off)
    ctor_p0 = ctor_registers - ctor_ins
    ctor_p1 = ctor_p0 + 1
    if max(ctor_p0, ctor_p1) > 0xF:
        raise DexError("StandardPlus constructor registers do not fit format 35c")
    constructor_units = [
        0x2070,  # invoke-direct, two arguments
        super_constructor,
        ctor_p0 | (ctor_p1 << 4),
        0x0012,  # const/4 v0, 0
        0x005B | (ctor_p0 << 12),  # iput-object v0, p0, mImpl
        impl_field,
        0x000E,  # return-void
    ]
    replace_method_body(
        patched, dex, constructor_off, constructor_units, "StandardPlusService.<init>"
    )
    for method_name, parameters in (
        ("onBootPhase", ("I",)),
        ("onStart", ()),
    ):
        _, method_off = dex.method_code(
            STANDARD_PLUS_CLASS, method_name, "V", parameters
        )
        replace_method_body(
            patched, dex, method_off, [0x000E], f"StandardPlusService.{method_name}"
        )

    patched[12:32] = hashlib.sha1(patched[32:]).digest()
    patched[8:12] = struct.pack("<I", zlib.adler32(patched[12:]) & 0xFFFFFFFF)
    result = bytes(patched)
    result_digest = hashlib.sha256(result).hexdigest()
    if EXPECTED_PATCHED_SHA256 and result_digest != EXPECTED_PATCHED_SHA256:
        raise DexError(
            f"patched classes.dex SHA256 {result_digest} != {EXPECTED_PATCHED_SHA256}"
        )
    print(
        f"Patched P2P method@{callback_method:#x}, code@{matches[0]:#x}, "
        "disabled StandardPlus service startup; "
        f"classes.dex SHA256 {result_digest}"
    )
    return result


def patch_jar(path: Path) -> None:
    with zipfile.ZipFile(path, "r") as source:
        entries = source.infolist()
        payloads = {entry.filename: source.read(entry.filename) for entry in entries}
    if "classes.dex" not in payloads:
        raise DexError(f"{path} has no classes.dex")
    payloads["classes.dex"] = patch_dex(payloads["classes.dex"])

    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
    ) as temporary:
        temporary_path = Path(temporary.name)
    try:
        with zipfile.ZipFile(temporary_path, "w", allowZip64=True) as output:
            for entry in entries:
                output.writestr(entry, payloads[entry.filename])
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {Path(sys.argv[0]).name} <semwifi-service.jar>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    patch_jar(path)
    print(f"Preserved the Android Wi-Fi Direct callback in {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
