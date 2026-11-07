"""Read-only, serial-pinned audit of the two user-connected S9+ phones.

No reboot, root request, partition writes, app data or secure-state reads.
The target partitions must already be mounted read-only by recovery.
"""

from pathlib import Path as _DeviceMarkerPath
_device_markers = _DeviceMarkerPath(__file__).resolve().parents[1].joinpath('private/device-markers.txt').read_text(encoding='ascii').splitlines()
if len(_device_markers) != 3 or any(len(v.strip()) < 8 for v in _device_markers):
    raise RuntimeError('Restore private/device-markers.txt with the three original device markers')
DEVICE_SERIAL_F, DEVICE_SERIAL_N = (v.strip() for v in _device_markers[:2])
from pathlib import Path
import hashlib
import json
import subprocess

root = Path(__file__).resolve().parents[2]
adb = root / "work/platform-tools-35.0.2/platform-tools/adb.exe"
out = root / "outputs/debug-20261005/reference-duhan"
out.mkdir(parents=True, exist_ok=True)
phones = {"reference": DEVICE_SERIAL_N, "target": DEVICE_SERIAL_F}
props = """ro.product.model ro.product.device ro.product.vendor.device
ro.boot.bootloader ro.boot.em.model ro.hardware ro.product.first_api_level
ro.build.version.sdk ro.build.version.release ro.build.version.security_patch
ro.vendor.build.version.sdk ro.vendor.api_level ro.build.type ro.secure
ro.adb.secure ro.debuggable service.adb.root ro.security.vaultkeeper.feature
ro.security.vaultkeeper.native ro.boot.kg ro.boot.kg.state sys.kg.state
sys.boot_completed ro.product.cpu.abilist ro.product.cpu.abilist32""".split()

def read(serial, command):
    result = subprocess.run([str(adb), "-s", serial, "shell", command],
                            capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=45)
    return {"exit_code": result.returncode, "stdout": result.stdout,
            "stderr": result.stderr}

audit = {}
for role, serial in phones.items():
    state = subprocess.run([str(adb), "-s", serial, "get-state"], check=True,
                           capture_output=True, text=True, timeout=10).stdout.strip()
    expected = "device" if role == "reference" else "recovery"
    if state != expected:
        raise RuntimeError(f"{role}: expected {expected}, found {state}; no action taken")
    audit[role] = {"serial": serial, "state": state}
    audit[role]["runtime"] = read(serial, "id; getenforce; uname -r; "
        + "for p in " + " ".join(props)
        + '; do echo "$p=$(getprop "$p")"; done; '
        + ('ps -AZ' if role == "reference" else 'ps -Z')
        + ' | grep -Ei "adbd|vaultkeeper|keymaster|knoxguard|kgclient|keystore|mcDriverDaemon|trustonic"')
    prefix = "" if role == "reference" else "/system_root"
    audit[role]["files"] = read(serial,
        f"ls -lZ {prefix}/system/lib64/libvkjni.so {prefix}/system/lib64/libvkmanager.so "
        "/vendor/bin/*vault* /vendor/bin/hw/*vault* /vendor/etc/init/*vault*; "
        f"sha256sum {prefix}/system/lib64/libvkjni.so {prefix}/system/lib64/libvkmanager.so "
        "/vendor/lib64/libvkmanager_vendor.so /vendor/lib64/libvkservice.so "
        "/vendor/bin/hw/android.hardware.keymaster@3.0-service "
        "/vendor/lib64/hw/android.hardware.keymaster@3.0-impl.so; "
        "grep -nE 'vaultkeeper|knoxguard|keymaster' /vendor/etc/vintf/manifest.xml")
    if role == "reference":
        audit[role]["services"] = read(serial,
            "pm path com.samsung.android.kgclient; "
            "service list | grep -Ei 'vault|knoxguard|keystore|adb'; "
            "cat /vendor/etc/init/android.hardware.keymaster@3.0-service.rc")
    else:
        audit[role]["mounted_configuration"] = read(serial,
            "cat /proc/mounts | grep -E ' /vendor | /system_root '; "
            "for f in /system_root/system/build.prop /vendor/build.prop "
            "/vendor/odm_dlkm/etc/build.prop /vendor/vendor_dlkm/etc/build.prop; "
            "do echo FILE=$f; grep -nE '^(ro.secure|ro.adb.secure|service.adb.root|"
            "ro.product.first_api_level|ro.security.vaultkeeper.feature|"
            "ro.security.vaultkeeper.native)=' $f; done; "
            "ls -lZ /vendor/etc/portkit/recovery-init/init.recovery.samsungexynos9810.rc")

audit["limitations"] = [
    "Reference SM-G965N and target SM-G965F have regional hardware differences.",
    "Target runtime properties here belong to TWRP, not normal Android.",
    "Reference shell permissions deny some vendor hashes; missing hash is not missing file.",
    "Absent reference KG client/backend does not verify genuine KG enrollment or compatibility.",
]
audit["reference_pulled_files"] = {
    name: {"size": (out / name).stat().st_size,
           "sha256": hashlib.sha256((out / name).read_bytes()).hexdigest()}
    for name in ["services.jar", "libvkjni.so", "libvkmanager.so"]
    if (out / name).is_file()
}
path = out / "connected-roms-audit.json"
path.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(path)
print("READ_ONLY_AUDIT_COMPLETE")
