# Bluetooth V6.1 source candidate

This patch contains exactly nine OS payloads for a fresh clone of the immutable B229 source tree (release SHA256 `b229ea6a5f2d83836697b7e40a2bfebbeaf868532235da1084873188b1424851`). It is not a flashable ROM ZIP. The eight V5 paths are retained, with the system JNI retargeted to the Bluetooth-local storage adapter; `system/lib64/libportkit_btstore.so` is the ninth path. `plan.json` pins each B229 input, payload hash, size, ownership, mode and SELinux label.

The V6.1 adapter source hash is `e50d3ece19ad99b03f90fbe7636deab5f9a47d346b9ce0eafd106ace6da6a040`; its binary hash is `f8f84453e625f846a4d19dd847dfd8f37a538e4660630d4a35030968b824f801`. The JNI hash is `0552f948eae808003c66e04d760153a490ee787823cf28506804934bd0aa7c0d`. `provenance.json` records explicit local build inputs, source/build hashes and the unchanged private caller ABI. The JNI executable sections preserve V5 controller behavior.

Android Keystore generates a separate non-exportable hardware key under Bluetooth UID1002 on each device. The adapter wraps the native 32-byte slot2 key/IV using actual AES/GCM, authenticated readback, tamper rejection and durable filesystem writes. V6.1 corrects JNI exception handling and confirms durability on authenticated reads and same-value retries. No VaultKeeper service or device-wide Common Criteria capability is introduced.

G965F has passed authenticated level1 key reopening, creation of a new owned-peer bond, read-only bond retention after reboot, secure RFCOMM echo after reboot and the current Shopee Play listing check. The bounded ON soak passed (915 seconds,59 samples,stable core PIDs,0 crash/targeted errors,Enforcing). ON/OFF choices and the protected bond survived reboot; final Bluetooth/BLE/Nearby state is OFF. Fresh flash/defaults and G965N remain `NOT_RUN`. See the explicit gates in `plan.json`; the current Play listing result is not a Play Integrity verdict or general catalog certification.

## Stage an isolated source tree

On the Linux build host, run `python3 port-kit/scripts/prepare-bluetooth-v6-1-build-tree.py --check-only` to validate B229 inputs without creating a candidate. Then run `python3 port-kit/scripts/prepare-bluetooth-build-tree.py --revision v6-1`. The default revision of the existing preparation script remains V5.

The V6.1 staging script creates only `workspace/custom-s947b-u14d-vrr0-bt6-1-20261009`, refuses an existing output, preserves source inode metadata during copying, applies the nine-file patch and requires exactly those nine inventory changes. An existing V5 candidate is not an accepted migration input: its JNI hash differs from the pinned B229 input.

The applicator validates the exact revision-specific path list, all payload hashes, unchanged guards, affected inventory rows and metadata-table inputs before OS writes. Linux apply checks ownership, modes, SELinux labels and capabilities. Local Windows checks cannot establish Linux metadata application.

No images or ZIP are rebuilt by these scripts. A later image build must rebuild system and vendor from this audited candidate and verify every generated inode and hash. Reusing B229 vendor images would discard the three restored vendor Bluetooth files. ODM and BOOT/kernel remain unchanged.

## Payload exclusion

Only the nine files listed in `plan.json` belong in `payload/`. No `/data` content, Android Keystore database/alias state, wrapped blob, lock or temporary file, bond configuration, EFS/NV, FRP/RPMB, metadata, phone log, screenshot, diagnostic APK, install/rollback script or private signing key is copied into the OS payload. Runtime state is generated on the target; evidence stays outside this patch. The retained Bluetooth APEX and framework/service guards prevent unrelated donor or signing changes.
