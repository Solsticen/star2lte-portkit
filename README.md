# S9+ S25 FE core + S26+ feature pack port kit

> **Compatibility status (2026-10-02):** the Android 16 S25 FE/S26 SYSTEM
> image currently fails before Android starts on the tested 4.9 DS-ACK
> Exynos9810 stack, even with the known-good Duhan init. It is kept as an
> experimental path and is not a trusted release. The boot-tested path now
> uses Duhan Android 15 as the core and a fixed, signed S26 media overlay;
> `scripts/build-duhan-s26-overlay.sh` builds that overlay on the VPS.

For the current Android 16 diagnosis, `scripts/build-system-rootfs-diff-test.sh`
creates a signed, approximately 1.2 MB OTA (200,704 bytes of changed SYSTEM
data) that changes only the 49 SYSTEM blocks belonging to the root skeleton.
It assumes the Android 16 init-test
SYSTEM image is already installed and does not touch BOOT, VENDOR or ODM.

The current VPS artifact is
`/home/mkla1111/s9-port-build/port-kit/artifacts/UN1CA-system-rootfs-diff-test-sign.zip`
(SHA-256 `de73c806d80c72c705076740b7714a942432e3e21e441a7e8b3c394bbed3bf63`).

This directory is the reproducible handoff package for building a fixed, non-Aroma Android 16 ROM for `SM-G965F` (`star2lte`). It supports Ubuntu 24.04 and the audited native CachyOS build host used for this release; every large input is selected and sealed before upload.

## Current answer: is it ready to build?

The complete local handoff is prepared and the three firmware inputs are sealed, so the kit is ready to upload to the VPS. The ROM is **not yet release-build-ready** until the Linux and physical-device gates pass. Run `tools/portkit.py status` for the current machine-readable result. The remaining validation gates are:

1. Extract the donors once on Linux. This produces the exact S26+ fingerprint and the S25 FE versus S26+ app diff.
2. Review the S26-only app allowlist. Hardware-facing packages and APK signers absent from the S25 FE base are rejected by policy.
3. Produce a control build, boot it on the physical S9+, and pass the device test matrix before enabling extra S26 apps.

The source bundle, exact Git LFS object snapshot, recursive submodule sources, Linux Python 3.12 and 3.14 wheels, both official Gradle distributions, the warmed Gradle dependency cache, the trusted ext4 kernel and a unique local OTA signing key are already present and SHA-256 locked. Source preparation verifies every materialized LFS path against the object SHA-256 recorded by the locked commit. Apktool (including its UN1CA patch) and signapk were rebuilt successfully from a fresh local Gradle home with `--offline`. The same locked cache supplies Android apksig 9.2.1 for cryptographic APK verification.

## Locked design

| Layer | Locked choice |
|---|---|
| Android core | Galaxy S25 FE `SM-S731B/EUX`, `S731BXXU1AYIB`, Android 16 / One UI 8.0 |
| Feature/identity donor | Galaxy S26+ `SM-S947B/EUX`, `S947BXXS4AZHA`, Android 16 / One UI 8.5 |
| Physical target | Galaxy S9+ `SM-G965F/PHN`, `G965FXXUHFVG4` |
| Base port | Unofficial UN1CA 9810 commit `cfacafeb0681a920cef5cdd723b6cec1cdedbb02` |
| Filesystem | ext4 |
| Kernel | DS-ACK v1.12 Enforcing, no KernelSU |
| Installer | fixed recovery updater script, no Aroma and no choices |
| Public app identity | donor-backed `SM-S947B / m2sxxx / m2s` props and exact partition fingerprints |
| Hardware identity | `star2lte / Exynos9810` retained in vendor, ODM, boot, modem and HAL layers |
| ADB | USB at boot, RSA prompt disabled, `adb root` allowed, TCP and TLS wireless ADB disabled |

## What “apps see S26+” means

Normal Android apps that read `Build.MODEL`, `Build.DEVICE`, `Build.PRODUCT`, partition fingerprints or Samsung system properties receive the S26+ identity extracted from the sealed donor. The final verifier rejects S9+ values from the public system/product identity.

The ROM deliberately keeps the real S9+ identity where drivers need it. Low-level diagnostics can still identify Exynos9810 from the kernel, bootloader, GPU, modem, sensors and vendor services. Hardware-backed attestation can also reveal that this is an unlocked custom-ROM device. Replacing those layers with S26 values would break hardware and does not create genuine S26 attestation.

This profile does not ship PIF hooks or props, keybox imitation, property-hiding daemons, Hide My Applist, games-specific props, Knox bypass hooks, TrickyStore or KernelSU. It removes fake locked/green boot properties so the real boot chain remains observable. It does not promise Play Integrity certification, Samsung Wallet or a green Knox state.

## Trust boundary

“Trusted” here means pinned inputs, auditable changes, unique ZIP signing, SELinux Enforcing with no `typepermissive` domains, enforced privileged-permission allowlists, fail-closed verification and no hidden integrity bypass. Optional UN1CA modules which download apps, add update clients, modify Knox/integrity behavior, hide apps/props, or add unrelated custom-ROM tweaks are disabled. It cannot mean secure physical USB access while the phone-farm contract is enabled: any computer with a USB data connection can get ADB without RSA approval and can request root. Keep deployed phones and USB hosts physically controlled.

The private OTA key is in `private/ota`. Back it up securely. Future update ZIPs must use the same key. Do not publish the `.pk8` file.

## VPS to rent

Use a native x86_64 Linux machine. Supported build profiles are Ubuntu 24.04 LTS with Python 3.12, or the audited CachyOS host with Python 3.14.7 and OpenJDK 21. The current host is CachyOS with 72 CPU threads, 125 GiB RAM and 463 GiB free on a 512 GB NVMe drive.

Minimum and recommended resources:

- 16 vCPU recommended; 8 vCPU hard minimum.
- 64 GiB RAM recommended; 48 GiB hard minimum.
- 500 GiB NVMe recommended; 300 GiB free is the hard gate.
- `/dev/fuse`, loop mounting, kernel mounts and passwordless `sudo` for the build account.
- At least 100 Mbps networking; 1 Gbps is preferable if firmware is downloaded directly there.

Avoid restricted OpenVZ/LXC containers that do not expose FUSE or mount capabilities. GPU is unnecessary. A 16 vCPU/64 GiB/500 GiB VM is the sensible cost target; 32 vCPU helps APK rebuilding but is not required.

## Before renting the VPS

All three firmware ZIPs are now present and sealed. Before upload, or after any copy operation, recheck them on this computer:

```powershell
& 'C:\Users\white\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' .\port-kit\tools\portkit.py status --full
```

`status --full` rereads roughly 48 GB. The local check passed on 2026-09-30; run it again after upload to the VPS. A missing file, changed byte, wrong build name or wrong known size blocks the pipeline.

## VPS workflow

Upload the complete `port-kit` directory without changing filenames. Then:

```bash
cd port-kit
chmod +x scripts/*.sh tools/portkit.py
./scripts/run.sh prepare
./scripts/run.sh control
```

The VPS needs package-repository access only for host packages installed by `apt` or `pacman`. UN1CA source, Python packages, Gradle itself and Gradle/Maven dependencies resolve from the locked local cache. `run.sh` selects the matching host bootstrap. See `VPS-HANDOFF.md` for the exact transfer, checkpoint and stop/resume procedure.

`prepare` performs these steps:

1. Verifies all hashes and VPS capabilities.
2. Installs Ubuntu dependencies.
3. Clones the exact source from the local Git bundle.
4. Restores each pinned submodule from its local archive.
5. Applies the trust, identity, ADB and installer overlay.
6. Builds UN1CA tools from the local Python and Gradle caches with Gradle offline mode enforced.
7. Seeds the three exact Odin packages without querying “latest”.
8. Extracts all three firmwares.
9. Generates the exact S26+ identity props, verifies every base/candidate APK with apksig, and emits only S26 candidates whose signer-certificate SHA-256 values already occur in the S25 FE base.

`control` builds S25 FE core with S26+ identity and media, then checks the unpacked ROM and final flash ZIP. It refuses an Aroma installer, KernelSU, PIF/keybox hooks or props, SELinux permissive domains, a permissive kernel, TCP/wireless ADB, a guessed fingerprint, fake bootloader integrity props, a vendor identity changed away from `star2lte`, or an unsigned input drift.

The Exynos9810 Wi-Fi compatibility step is also fail closed. It accepts only the SHA-256-pinned S25 FE `semwifi-service.jar`, verifies that Samsung's replacement Wi-Fi Direct `onDeviceFound()` callback is still empty, locates the exact `setupIface()` call from the DEX method and class tables, and preserves Android's discovery callback. The same structural DEX patch disables the unsupported StandardPlus service startup. Its patched DEX hash is pinned, and the expected patched methods were checked by disassembling the result with Apktool while Samsung's remaining bytecode stays untouched.

After the control ROM boots, review `generated/s26-feature-pack.candidates.tsv` together with `generated/s26-feature-signers.json`. The policy accepts only complete `app/` or `priv-app/` units, rejects hardware, telephony, security, SystemUI, Settings, permission-controller and package-installer services, and admits a candidate only when all APK signatures verify and every signer certificate is already represented in S25 FE. The report records each APK's size and SHA-256. The feature build repeats the cryptographic audit and content-hash check against the extracted donors so an edited or stale report cannot authorize a payload. Copy only reviewed rows to `generated/s26-feature-pack.approved.tsv`, reapply the overlay and build:

```bash
./scripts/run.sh feature
```

The finished ZIP and SHA-256 file are placed in `artifacts/`. The release gate validates the Android whole-file OTA signature, embedded certificate, exact kernel hash, fixed installer structure and unpacked trust policy before copying the artifact. The signer report is copied with the release records.

## Required flash and device gates

The final release is accepted only after all of these pass on the real `SM-G965F`:

1. TWRP verifies the model assertion and completes the fixed clean-flash path.
2. First boot reaches Android with SELinux Enforcing.
3. Display, touch, Wi-Fi, Bluetooth, SIM, IMEI, calls, SMS, mobile data, audio, cameras, fingerprint, sensors, NFC, GPS, charging and deep sleep pass.
4. `getenforce` reports `Enforcing`, no `typepermissive` declarations exist in the shipped policy, and boot/logcat show no denial-driven service crash loops.
5. Before touching Developer options, `adb devices -l` reports `device` on a PC with no stored key.
6. `adb root` restarts adbd as root and `adb shell id` reports UID 0.
7. No TCP/TLS ADB listener exists on the phone.
8. Ordinary test apps report `SM-S947B / m2sxxx / m2s` and the exact donor partition fingerprint.
9. Vendor properties still report `star2lte`, preserving the physical hardware stack.
10. Reboot, shutdown, recovery reboot and a second clean flash all succeed.

The first repartition of an untouched legacy layout can require recovery to reboot and flash the same ZIP again if TWRP cannot refresh the partition table in place. The installer fails closed in that case. Once the required layout exists, the package is a single fixed flash with no Aroma choices.

## Directory map

```text
port-kit/
├── assets/                 # pinned non-KernelSU kernel
├── cache/                  # exact Git bundle and submodule archives
├── config/                 # build profile
├── firmware/               # three large Samsung archives go here
├── generated/              # donor inventory, identity and reviewed allowlist
├── manifests/              # source, asset, firmware and feature policy locks
├── overlay/                # source config and final ROM modules
├── private/ota/            # unique recovery ZIP signing key
├── scripts/                # VPS stages
└── tools/portkit.py        # sealing, patching and verification
```
### Boot repair artifact (2026-10-02)

`artifacts/UN1CA-bootfix-stock-g965f-dsack-sign.zip` is a recovery-compatible boot repair test for the physical G965F. It restores a complete stock G965F FVG4 boot base before applying the verified DS-ACK kernel. The installer does not write `ramdisk.img` directly to the BOOT block device.
