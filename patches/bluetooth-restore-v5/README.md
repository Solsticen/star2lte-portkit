# Bluetooth V5 — source build candidate

Base: the frozen B229 Galaxy S26+ / U14D / VRR0 release. This directory contains exactly eight OS payload files and their hash/metadata plan. It is **not a flashable ZIP**.

The change restores the genuine S9 Bluetooth controller/service and its declarations. Six native instructions gate unsupported Samsung DBFW+ capability/diagnostic paths; standard HCI timeout checks and cryptography remain unchanged. The original signed Bluetooth APEX is retained. Bluetooth, Android BLE always-scan and Samsung Nearby scanning default OFF, with subsequent user choices retained.

G965F has passed ON soak, owned S10 discovery, existing-bond checks on both phones and secure RFCOMM echo. **Reboot bond persistence FAILED:** the normal-app API returned BOND_NONE after reboot, and native storage logged an unavailable encryption key. V5 is not production qualified; its OS delta is retained as a reproducible diagnostic candidate. G965N, fresh defaults and headset audio profiles have not been qualified. This candidate does not certify Google Play eligibility or Play Integrity.

## Apply to an isolated Linux build directory

`prepare-bluetooth-build-tree.py` copies the audited B229 source tree to a new candidate, preserves inode metadata, applies all input guards before writes, then verifies that exactly the eight declared inventory rows changed. The clean image builder must subsequently verify each generated filesystem inode and hash.

The source files are in `port-kit/scripts`:

- `apply-bluetooth-restore-tree.py`
- `prepare-bluetooth-build-tree.py`
- `patch-bluetooth-dbfwplus-unsupported.py`
- `patch-bluetooth-legacy-capabilities.py`
- `build-nearby-default-off.py`
- `build-bluetooth-defaults-rro.py`

No user app data, bond keys, IMEI, EFS/NV, metadata, FRP, secure storage, RPMB, phone logs, disposable probes or private signing keys are included. Runtime peer evidence remains outside the source payload.
