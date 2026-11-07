# VPS handoff runbook

All three firmware ZIPs are present and the local `status --full` firmware gate passed on 2026-09-30. This runbook applies to Ubuntu 24.04 and to the audited native CachyOS host. The rented CachyOS machine has 72 CPU threads, 125 GiB RAM, 125 GiB zram swap and 463 GiB free on a 512 GB NVMe drive.

## 1. Finish the local gate

Place these exact files in `firmware/`:

- `EUX-S731BXXU1AYIB-20250925082821.zip`
- `EUX-S947BXXS4AZHA-20260814073341.zip`
- `PHN-G965FXXUHFVG4-20220822172600.zip`

The files are already sealed. Run this final local check from the directory above `port-kit` before upload:

```powershell
& .\port-kit\status.ps1
& .\port-kit\status.ps1 --full
```

The firmware line must be `[OK]`; identity and feature lines remain blocked until Linux extraction.

Keep `private/ota/portkit_ota.pk8` private. It must be transferred to the VPS for this build, then removed with the VPS when the verified ZIP and build records have been downloaded.

## 2. Transfer without recompressing firmware

Use SFTP, `rsync`, or the provider's volume upload. Preserve filenames and timestamps. Upload the whole `port-kit` directory. Recompressing the Samsung ZIPs changes their sealed hashes and is rejected.

After upload:

```bash
cd /path/to/port-kit
chmod +x scripts/*.sh tools/*.py
python3 tools/portkit.py status --full
```

Do not continue unless the source/toolchain/kernel, firmware and OTA-key lines are `[OK]`. The code/policy lock also rejects any changed, missing or injected build-control file.

## 3. Prepare and inventory

Capture a persistent log:

```bash
mkdir -p logs
set -o pipefail
./scripts/run.sh prepare 2>&1 | tee "logs/prepare-$(date -u +%Y%m%dT%H%M%SZ).log"
```

This stage installs Ubuntu or CachyOS packages through the matching bootstrap, restores all pinned sources, builds the toolchain from local Python/Gradle caches, extracts the three firmwares, validates API/build assumptions, writes the exact S26+ identity and creates the S26-only app candidate list. The CachyOS profile requires the sealed Python 3.14.7 wheel set and OpenJDK 21. Android apksig 9.2.1 verifies every inspected APK and writes each candidate APK's size, SHA-256 and signer evidence to `generated/s26-feature-signers.json`; candidates with a signer absent from S25 FE are left out of the TSV.

Stop immediately if `generated/compatibility-gate.json` has `"passed": false`. Do not edit the result to bypass the gate.

## 4. Control build

```bash
set -o pipefail
./scripts/run.sh control 2>&1 | tee "logs/control-$(date -u +%Y%m%dT%H%M%SZ).log"
```

Download the signed control ZIP, its `.sha256`, the log and every JSON file in `artifacts/`. Flash the control ZIP on the physical S9+ and complete the device gates in `README.md` before adding S26-only apps.

If the provider supports stop/resume with persistent NVMe, stop compute billing during the physical-phone test. Keep the disk snapshot or attached volume; `workspace/` and `out/` avoid a second extraction/build-dependency pass.

## 5. Approve the S26 feature pack

Review `generated/s26-feature-pack.candidates.tsv` and its evidence in `generated/s26-feature-signers.json`. Each accepted row must keep the three tab-separated fields and replace the generic note with a concrete API and behavior compatibility reason. Create `generated/s26-feature-pack.approved.tsv` from reviewed rows only.

The validator accepts complete S26 `app/` and `priv-app/` units. It rejects vendor/ODM/kernel payloads and hardware, radio, telephony, security, SystemUI, Settings, permission-controller and package-installer services. It also re-verifies all approved APKs from the extracted donor and requires every observed signer-certificate SHA-256 to exist in the freshly audited S25 FE base.

```bash
python3 tools/portkit.py validate-feature-pack --source workspace/un1ca
set -o pipefail
./scripts/run.sh feature 2>&1 | tee "logs/feature-$(date -u +%Y%m%dT%H%M%SZ).log"
```

Download the final signed ZIP, `.sha256`, build log, approved TSV and JSON records from `artifacts/`.

## 6. Final acceptance and cleanup

Verify the downloaded ZIP hash locally and flash it twice from a clean state. The release is accepted only after the complete hardware, identity, ADB, SELinux and reboot matrix in `README.md` passes.

Delete the VPS only after the final ZIP, logs and build records are safely stored. Keep the local OTA private key backed up offline; it is needed to sign future updates accepted as the same ROM lineage.
