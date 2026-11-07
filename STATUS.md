# Readiness status â€” 2026-09-30

## Ready locally

- Exact UN1CA Android-16 commit is stored in a verified 2.09 GB Git bundle.
- All direct and nested submodule sources are present; Android tools and EROFS archives preserve recursive submodules and symlinks.
- Linux Python 3.12 and 3.14 wheels, Gradle 8.14.4/9.5.1 distributions and the Gradle module cache are SHA-256 locked. Apktool with the UN1CA patch and signapk both completed clean builds from a new Gradle home with `--offline`.
- Native CachyOS support is locked for the rented host: Python 3.14.7, OpenJDK 21, pacman dependency bootstrap and pacman package inventory. Ubuntu 24.04 remains supported.
- DS-ACK v1.12 SELinux Enforcing ext4 kernel without KernelSU is stored and locked.
- A unique 4096-bit RSA OTA signing key is locked. A real signapk whole-file test ZIP passed embedded-certificate and signature verification.
- S25 FE, S26+ and S9+ model/build/version inputs are pinned, with fail-closed API and identity contracts after extraction.
- The three Samsung full-firmware archives are present and sealed. Full verification passed on 2026-09-30: outer MD5/SHA-256, every ZIP member CRC, every member SHA-256 and all 16 embedded Odin TAR MD5 trailers matched.
- Fixed non-Aroma installer, exact S26 identity generator, USB ADB/root profile and release verifiers are scripted.
- A locked apksig 9.2.1 helper verifies each APK and records the APK size/SHA-256 plus DER X.509 signer-certificate SHA-256 values. S26 feature candidates are emitted only when every signer is already present in the S25 FE base; the feature build repeats the audit from extracted firmware and rejects content drift.
- Release policy disables 27 optional UN1CA modules, including all dynamic APK downloads, update clients, PIF/keybox/property hiding, HMA, games props, Knox bypass/removal, KernelSU staging and unrelated UI tweaks.
- The final trust module deletes fake boot/integrity props, enforces privileged-app allowlists and removes every SELinux `typepermissive` domain declaration. The unpacked-ROM verifier rejects any survivor.
- Build-control code, policies, overlays and documentation are protected by `manifests/kit-code-lock.json` after the final seal.

## Blocking release build

- Exact S26+ public build props and the donor compatibility report require Linux extraction of those sealed files.
- The S26-only app allowlist and signer compatibility report cannot be reviewed until the donors are extracted.
- No trusted control build has booted on the physical S9+ with all SELinux domains enforcing. Any missing explicit policy rules must be fixed from real AVC evidence; permissive-domain fallback is forbidden.

## Android 16 compatibility finding â€” 2026-10-02

- The S25 FE/S26 Android 16 SYSTEM image was written successfully to the
  physical SYSTEM partition and mounted in recovery with the exact tested
  Exynos9810 kernel, ramdisk, vendor and ODM stack.
- Replacing the Android 16 `/system/bin/init` with the known-good Duhan init
  did not reach Android; the phone reset in a boot loop before ADB or a useful
  pstore kernel log appeared. This is a userspace/kernel contract failure, not
  an image-size or block-write failure.
- This initial interpretation was superseded by the 2026-10-03 investigation:
  the failure does not establish that Android 16 cannot run on this kernel.
  The active user-authorized work continues on Android 16; the user has
  explicitly requested that the phone not be reverted to Duhan.
- A rootfs-only diagnostic was prepared from that evidence. It applies 49
  changed SYSTEM blocks (200,704 bytes; signed ZIP SHA-256
  `de73c806d80c72c705076740b7714a942432e3e21e441a7e8b3c394bbed3bf63`) and
  leaves BOOT, VENDOR and ODM untouched.

The local firmware gate is complete. The kit is being transferred to the audited CachyOS host described in `VPS-HANDOFF.md`. After upload, run `status --full` before starting `prepare` so transfer corruption is detected before extraction.
## 2026-10-02 boot handoff investigation

- The Exynos9810 boot partition is 57,671,680 bytes (55 MiB) on the test S9+.
- The first BOOT dump was cut short when recovery ADB reset; its 8 MiB length was not the partition size.
- The OTA payload `exynos9810/ramdisk.img` is a valid Android boot template
  containing a compressed cpio ramdisk and DTB, but a zero-sized kernel. The
  earlier description of this payload as raw cpio was incorrect. The installer
  must assemble and verify a complete BOOT before writing it; a zero-kernel
  template by itself is not a bootable image.
- A recovery-compatible boot repair ZIP is available at `artifacts/UN1CA-bootfix-stock-g965f-dsack-sign.zip` (SHA-256 `66baba7b13499c634ff023f39b1edd035ee7125f6356f8f4bb84dee1d8e378ae`). It writes a stock G965F FVG4 boot base, then installs the trusted DS-ACK kernel using the G965F DTB path.
- The Android 16 rootfs-only patch still reset before Linux printk, so BOOT handoff remains the active test gate.

## 2026-10-03 current Android 16 investigation

This investigation continues with Android 16 installed. The earlier conclusion
that the 4.9 kernel was definitively incompatible was premature; a release is
still blocked by the physical boot test, but the failing component is unproven.

- Replaced the mismatched SYSTEM init with the current build output. Recovery
  readback SHA-256 is `c16260b86d386b2cb7313fb014e575fa96e1c63de7fe7884fdcecaffda6d2b21`.
  The old init is backed up at `/cache/portkit-init-before.bin`.
- The user reports another boot loop and manually returned to TWRP. The captured
  `outputs/debug-20261003/last_kmsg-init-replaced.txt` contains repeated normal
  BOOT loads and TWRP Linux logs, with no corresponding DS-ACK Linux failure
  message. Missing printk does not establish a failure before Linux starts.
- A full BOOT backup exists on the phone at `/sdcard/portkit-boot-current.img`
  (57,671,680 bytes, SHA-256
  `795b94a652f8ec2b33a15511c50f3cc99c9deba8b9202873bee8211737b51fd9`).
  Host copies are incomplete and must not be used for restoration.
- Reconstructed the G965F kernel and DTB from the actual BSDIFF payloads for
  inspection. Kernel SHA-256 is
  `cdaa4b6d42f9a5cfdfba0e7cee5327e55b50a396e595ecd4c82ae0cc477102a6`;
  DTB SHA-256 is
  `20917e427ea02fd219bff84afa119593b5225dec1b7b0347481f9e2596b7cc9b`.
  These are payload hashes, not yet a comparison against BOOT readback.
- A signed stock-kernel diagnostic is ready at
  `artifacts/UN1CA-android16-stock-boot-diagnostic-sign.zip` on the VPS. Its SHA-256
  is `d3e742c3ee7a07fc2ad5bbd2d1599653d3fd1298ef2fed13e6561a9cfad0463d`.
  It backs up BOOT, writes and verifies the stock diagnostic BOOT, and preserves
  SYSTEM/VENDOR/ODM. It has not been flashed or boot-tested.
- ADB currently loses USB transport when transferring BOOT backups. The latest
  successful device read confirmed the installed Android 16 init hash. Reconnect
  in TWRP before flashing the diagnostic and collecting a new failure log.
- Do not invoke a working init directly inside a recovery chroot: it can execute
  init actions. Use a linker dependency inspection in an isolated namespace if
  needed. Do not infer successful normal boot from a recovery chroot invocation.

## 2026-10-03 subsequent vendor and policy diagnostics

- The stock-kernel test **was flashed** and produced an actionable init log:
  Android 16 init reached policy compilation, which failed at the reference
  to `sec_kernel_debugfs` in plat_sepolicy.cil:34956. The vendor on the phone
  was the old Android 12/N770F policy31 stack, not the intended built policy33
  vendor. The earlier untested/USB-blocked notes above are historical.
- Replaced VENDOR and ODM from the existing signed ROM, after full raw partition
  backups on the phone under `/sdcard/portkit-before-vendor33/`. Installed
  vendor policy SHA-256 is
  `e88193da6b16dc55a4a2e4e10d2cfb61ba42a27686a53018891b3ac7bddec94a`.
- Corrected SYSTEM init's label to `u:object_r:init_exec:s0` (root:2000,0750).
  Its binary SHA-256 remains `c16260b86d386b2cb7313fb014e575fa96e1c63de7fe7884fdcecaffda6d2b21`.
- Reconstructed and compared the actual installed DS-ACK kernel bytes: they
  match `cdaa4b6d42f9a5cfdfba0e7cee5327e55b50a396e595ecd4c82ae0cc477102a6`.
  Assembled intended ramdisk, kernel and DTB into a complete Enforcing BOOT;
  its verified image-prefix SHA-256 is
  `fa76fdecebc547ae3bc6c9713fd8220114cca10f4ec6c3a98aa10741fae4e72b`.
  This complete image still bootloops without a corresponding DS-ACK printk
  section in the log retrieved from TWRP.
- The public DS-ACK kernel source declares maximum policy format30. Android
  init compiles format33 by default. Compiled the actual installed CIL inputs
  with the normal init options, changing only output format to30. Installed
  this precompiled policy with matching SYSTEM/SYSTEM_EXT/PRODUCT identifiers.
  Policy SHA-256 is `4062a455dc27d49aba1b86010ee9c625a95a777bdb4f5ea50bf04d654e0f1829`.
  Binary header inspection confirms format30 and an **empty permissive-domain
  bitmap**; the format33 probe also has an empty bitmap. The stricter neverallow
  probe still fails and is a separate release gate; the normal init compilation
  uses `-N`. No policy was loaded into the running recovery kernel.
- The user confirmed that complete DS-ACK BOOT plus precompiled policy30 still
  bootloops. This compatibility fix has not established the remaining cause.
- Current test BOOT is a stock kernel control with Enforcing set in the header
  and all six DTBs, with Android16 SYSTEM, vendor33 and precompiled policy30
  retained. Image size33,757,728, verified prefix SHA-256
  `eb6acdb9c6e41078365048d22296f1f8cf1ab8f65d34f848ae3ae483e44afc8a`.
  Full previous BOOT is backed up at
  `/sdcard/portkit-before-policy30-stockcontrol.img`. Await normal-boot result
  and, if it fails, capture a fresh TWRP log before another modification.
- Logs/artifacts are in `outputs/debug-20261003/`; new scripts preserve a
  reproducible policy30 compiler, installer, binary-header audit and stock
  control image builder. A trusted release has **not** booted yet.

## 2026-10-03 APEX bootstrap failure isolated

- The stock Enforcing control with vendor33 and precompiled policy30 loads
  SELinux successfully and reaches Android16 **second-stage init**. This is
  confirmed in `last_kmsg-stock-policy30.txt`; no longer blocked in compilation
  or policy loading for this control configuration.
- The immediate reboot cause is `apexd-bootstrap` exit1 and
  `reboot,bootloader,bootstrap-apexd-failed`. Five bootstrap APEX mounts fail
  with EINVAL, including runtime/i18n/tzdata/vndk33/virt. The kernel reports
  loop I/O errors and cannot read their ext4 superblocks. Each attempt also
  reports unsupported `LOOP_SET_BLOCK_SIZE`.
- The installed tzdata APEX passes ZIP payload extraction. Its uncompressed
  ext4 payload starts at byte8192. Both the unchanged ZIP at this offset and
  the extracted payload mount successfully **read-only** in recovery using
  normal buffered loop backing-file reads. No APEX was edited or resigned.
- Official Android16 `apexd_loop.cpp` opens loop backing files with O_DIRECT
  and requests 4096-byte loop blocks. The old kernel lacks that ioctl. The
  actual donor ARM64 binary's corresponding open flags are0x90000
  (O_CLOEXEC|O_DIRECT). Applied a pinned one-byte binary change to the one
  instruction at virtual/file address0x9d9d8, changing flags to0x80000
  (O_CLOEXEC). Verified with llvm-objdump and unchanged binary size.
- Original apexd SHA-256:
  `d8aa88aae4ed0cba00394d2af877c42b2094299d77248b0af89c1f42f5b1e970`;
  patched SHA-256:
  `214f4e1dbfc879aca0d35c3e6a4c899a2bf9337478a86aa61bbd760f3b51ffce`.
  The original is preserved at `/cache/portkit-apexd-before-buffered`.
  Installed patched SYSTEM binary as root:2000,0755,apexd_exec and verified
  readback. This does not modify signature/verity verification instructions.
- Current boot test retains stock Enforcing BOOT, vendor33 and policy30,
  with only this additional apexd compatibility patch. Await physical test
  result and fresh failure log if necessary. This patch is not yet proven to
  resolve bootstrap or produce a complete Android boot.

## 2026-10-03 APEX mount progress and init exception

- Fresh `last_kmsg-apexd-buffered.txt` confirms the unchanged i18n APEX now
  mounts successfully. PID1 then aborts with signal6 while handling the mount
  event; its backtrace reaches libc++ filesystem posix_stat/__status through
  init SetMountProperty/GetRootDisk. No stat errno is recorded, so the exact
  reason for the filesystem query failure remains undetermined.
- Disassembly confirms libc++ calls stat, not statx. Init passes a null
  error_code pointer to filesystem::__status even though GetRootDisk already
  has a valid error_code at sp+0x38 for its directory iterator.
- Applied a pinned single-instruction init patch at VA/file offset0x9cebd4:
  mov x1,xzr -> add x1,sp,#0x38. A failed metadata query should return false
  instead of throwing an uncaught C++ exception from this call. No signature
  or policy checks were changed. The existing directory-iterator error_code
  storage and unchanged call target were verified with llvm-objdump.
- Installed init SHA-256
  `1d84c4adb9e447596f63d93fc36cb57606d98d62518a9ae6b11bbabd55e5fabf`,
  root:2000,0750,init_exec. Correct original c162... is preserved at
  `/cache/portkit-init-before-mount-errors.bin`; the older, different init
  backup was preserved separately. Rebooted for normal-boot testing.
- Stock Enforcing BOOT, vendor33, policy30 and buffered apexd remain installed.
  Await device result; a trusted release and full Android boot remain unproven.

- The next stock-control log `last_kmsg-init-mount-errors.txt` proves the init
  exception is resolved: all five bootstrap APEX packages mount and activate,
  and apexd-bootstrap exits0. The stock kernel then reports DEFEX safeplace
  violations for `/apex/com.android.runtime/bin/linkerconfig` and
  `/vendor/bin/boringssl_self_test32`, killing each with signal9. The self-test
  never runs, and its reboot_on_failure causes `boringssl-self-check-failed`.
  This is not evidence of a failed cryptographic self-test.
- Reinstalled complete DS-ACK Enforcing BOOT fa76... while retaining verified
  patched init1d84..., apexd214f... and policy30 4062.... Full stock control BOOT
  backup is `/sdcard/portkit-stock-control-before-dsack-apex.img`; its prefix
  matches eb6a.... Readback confirms the DS-ACK BOOT prefix exactly. Await
  this boot result before further changes. Crypto self-tests remain enabled.

## 2026-10-03 unlocked stock control after DS-ACK retest

- DS-ACK with both binary fixes still loops. `last_kmsg-dsack-apex.txt`
  contains older stock/recovery Linux sections and subsequent bootloader
  resets without a corresponding DS-ACK Linux section. Do not attribute
  the historical stock DEFEX messages in that buffer to this DS-ACK test.
  Retrieved pmsg contains recovery ADB/graphics messages only.
- Recovery reports ro.boot.verifiedbootstate=orange, warranty_bit=1. The
  stock kernel payload contains the verifiedbootstate setup string and
  "Device is unlocked and DEFEX will be disabled." The DS-ACK source at
  V1.12 shows DEFEX OEM-unlock dependency; orange skips its enforcement.
- Built stock Enforcing BOOT retaining kernel and ramdisk bytes unchanged,
  adding androidboot.verifiedbootstate=orange to both Android header cmdline
  and all six DTB chosen/bootargs. Existing other FDT property values are
  compared unchanged; FDT sizes/offsets and Android SHA1 are recomputed.
  BOOT size33757728, SHA-256
  `972e2091663de136858255b571aa73135e4ca054848d226db51df6a281e8b577`.
- Flashed and verified that image prefix. Full previous DS-ACK BOOT backed
  up to `/sdcard/portkit-dsack-before-stock-unlocked.img`, prefix fa76....
  Init1d84..., apexd214f..., vendor33/policy30 retained. SELinux Enforcing
  and BoringSSL tests remain; DEFEX will be skipped if this boot state is
  consumed by the stock kernel. Await new normal-boot result and log.

- User returned the unlocked stock control to TWRP. Its new log still shows
  DEFEX safeplace kills and BoringSSL-triggered reboot; adding orange did not
  establish a working DEFEX OEM-unlock path. Exact normal-boot command line
  consumption remains unverified; do not claim DEFEX was disabled.
- Read RECOVERY as a reference without modifying it. Its kernel is
  31455240 bytes, SHA-256
  `1228ba84942d1b16f565c42af242eaf1ce084eb373f71cfa40fee74a7e7ef594`.
  Embedded config has SELinux and Binder/binder,hwbinder,vndbinder, with
  CONFIG_SECURITY_DEFEX unset. That kernel is known to boot this phone into
  recovery, but Android16 compatibility is not established.
- Built a diagnostic BOOT from that kernel and matching DTBH hwrev26..255,
  retaining the Android stock-control ramdisk. Changed the matching DTB's
  SELinux bootarg to Enforcing, retained Enforcing header, recomputed boot
  SHA1. No wait,verify strings existed in that recovery DTB.
  Size32665616, SHA-256
  `adcf0add118b37a4e9068bb5c487817b9b625426c5a0eb1947bcb1d2434236cf`.
- Flashed and verified adcf... prefix; previous full BOOT preserved at
  `/sdcard/portkit-stock-unlocked-before-kernel-control.img` with972e... prefix.
  Android16 SYSTEM with init/apexd fixes, vendor33 and policy30 remain installed.
  RECOVERY partition and userdata untouched. Await diagnostic boot result.

## 2026-10-03 ARM32 runtime gap and compatibility diagnostic

- New `last_kmsg-kernel-control.txt` confirms the recovery-derived kernel
  reaches Android16 second-stage init and activates all five bootstrap APEX
  packages without DEFEX killing linkerconfig. Next reboot is BoringSSL32
  execv ENOENT/status127, not a cryptographic test failure.
- Vendor self-test32 exists (2836 bytes, ELF32) and requests PT_INTERP
  `/system/bin/linker`. Its symlink points to runtime APEX's bin/linker,
  but the actual donor APEX only contains linker64/lib64 and no lib directory.
  SYSTEM's bootstrap linker32 and bootstrap lib32 were also absent.
- Pulled pinned legacy-port runtime APEX from VPS: SHA-256
  `67e5931f6cc39fe130abe2db5e61146fe6f2b3691ad08fa6b9b519d6e2f49300`.
  Extracted its four ARM32 bionic libraries and matched each against the
  source LFS pointers. Legacy bootstrap linker32 SHA-256
  `ac0b1fefbed50e1f99f2bf5d889c1655b85780bbf08f7788101834159557d6ef`.
- Installed only ARM32 bootstrap linker and lib32/bootstrap files, redirected
  `/system/bin/linker` to `/system/bin/bootstrap/linker`, and added an ARM-only
  ld.config.arm.txt with vendor, system, runtime and VNDK33 namespaces.
  This is a diagnostic config; its library exports require release review.
  Original linker target preserved at `/cache/portkit-abi32-before/`.
  Donor runtime APEX and all ARM64 runtime files remain untouched.
- Safe recovery functional probe binds SYSTEM, VENDOR, VNDK33, dev/proc into
  a temporary cache root and executes **only** vendor boringssl_self_test32.
  It returned0 with restored linker/bionic and VNDK33 crypto/libc++ libraries.
  No init executed or policy loaded in recovery. This does not establish
  SELinux-enforcing Android boot or trusted release success.
- Initial installer reached library/config installation but did not finish
  symlink replacement. Completed with ln -sfn, confirmed the interpreter
  through the successful self-test. Updated reproducible installer to -sfn.
  Unmounted all diagnostic binds/loops, rebooted with adcf... kernel control.
  Await normal-boot result and fresh log.

- Normal-boot `last_kmsg-abi32.txt` confirms vendor BoringSSL32 **and**64 each
  return0 under this Enforcing kernel control. Next failure is a SYSTEM32
  self-test requested by init.boringssl.zygote64_32.rc, while that executable
  is absent. Donor SYSTEM only has app_process64, with ro.system.product CPU
  ABI already ARM64-only. Legacy VENDOR still supplies ro.zygote=zygote64_32
  and vendor ARM32 ABI, causing an incompatible framework configuration.
- Set VENDOR's ro.zygote=zygote64 and explicit SYSTEM ro.product.cpu.abilist
  and abilist64=arm64-v8a, abilist32 empty. Preserved vendor's own ARM32 ABI
  declarations and compatibility linker for native HALs. Matching
  init.zygote64.rc/init.boringssl.zygote64.rc exist; ARM64 tests remain enabled.
  Original props preserved in `/cache/portkit-abi64-properties-before/`.
- SYSTEM build.prop SHA-256 now
  `4d0e253197706818a26da6330b5d56b512762e45110d0fc57491db1a31251abf`;
  VENDOR build.prop now
  `7cf7c4ee2076b45a22a7f868e2cd7463540b965aa7ec2ccd6120fea9fdb01b89`.
  Checked before/after hashes and rebooted with adcf... BOOT. Await boot result.

## 2026-10-03 full APEX start and BPF kernel compatibility

- `last_kmsg-abi64.txt` reaches post-fs-data, initializes user0, derives
  classpath, completes art_boot and activates **44 APEX packages**. No longer
  rebooting for missing SYSTEM32 BoringSSL. Immediate reboot is now
  bpfloader-failed: NetBpfLoad v0.47/API36 rejects kernel4.9.118 with
  "Android U requires kernel 4.14." Official Android16 loader source also
  has subsequent API35>=4.19 and 25Q2/API36>=5.4 version gates plus JIT checks.
- Compiled a tiny freestanding ARM64 BPF capability probe on VPS. It only
  creates temporary map/program FDs, closes them, and never pins or attaches
  programs. Recovery-derived kernel supports basic HASH/ARRAY/per-CPU maps,
  SOCKET_FILTER/SCHED_CLS/XDP/CGROUP_SKB. OBJ_GET_INFO_BY_FD, DEVMAP, SOCKMAP,
  RINGBUF and CGROUP_SOCK_ADDR fail EINVAL. CONFIG_BPF_JIT is unset. A version
  bypass alone would not provide the missing APIs. Probe result saved as
  `bpf-capabilities-recovery-kernel.txt`.
- DS-ACK V1.12 source actually contains OBJ_GET_INFO_BY_FD, SOCKMAP/RINGBUF
  definitions and CGROUP_SOCK_ADDR backports, so its compatibility must be
  tested separately; its source/config still does not prove all features work.
- Built a kernel-only DS-ACK/TWRP userspace probe for BOOT (RECOVERY unchanged):
  size48826384, SHA-256
  `36b7dc33fe583e468eaec93f0ce589d1b0f337a1889f7434ef35e0f5769226e8`.
  DS-ACK kernel cdaa... and original matching DTB, original TWRP ramdisk
  3cae...; permissive only for this temporary recovery diagnostic. This is
  not an Android normal-boot or trusted-release configuration.
- Full previous BOOT backed up at `/sdcard/portkit-before-dsack-recovery-probe.img`,
  prefix adcf.... Probe image write/conv=fsync completed. Reboot interrupted
  the installer before final readback verification (session exit1); verify
  its prefix on return to recovery before interpreting a failed kernel test.
  Await whether DS-ACK can boot TWRP userspace from BOOT and expose ADB.
- Started a separate pinned V1.12 shallow kernel checkout on VPS at
  `/home/mkla1111/s9-kernel-diagnostic` for build/source diagnostics.

- DS-ACK/TWRP probe bootloop confirmed by user. Readback of BOOT prefix
  matches `36b7dc33fe583e468eaec93f0ce589d1b0f337a1889f7434ef35e0f5769226e8`.
  Original TWRP recovery remains accessible. New confirmed log saved as
  `last_kmsg-dsack-twrp-confirmed.txt`; bootloader selects hwrev26 DTB and
  starts the kernel, but no fresh Linux trace establishes the failure site.
- Fresh V1.12 checkout at pinned commit
  `914eabe7b6799ab0eb159360a5f9731dd50d0f1d` has a dangling
  `drivers/kernelsu -> ../KernelSU-Next/kernel` symlink, with no tracked
  submodule at that path. Diagnostic build disables KernelSU and removes
  that missing Kconfig include. Also removes ARM32-only -mfloat-abi=hard
  flags incorrectly applied to ARM64 C/assembly/link commands.
- Added reproducible prepare/build scripts; build output is isolated at
  `/home/mkla1111/s9-kernel-out-diag1`. Merges upstream common + star2lte +
  eur + apollo configs, enables actual BPF/JIT, disables KASLR for first
  debugging run, and requests extra boot logging. This is a diagnostic
  build, not a tested production kernel. Source BPF backports do not prove
  equivalent support in the published DS-ACK binary.
- Additional source/build repairs are recorded in prepare-kernel-diagnostic.py:
  omitted nonportable private LLVM optimizer flags, selected LLVM lld for
  ARM32 vDSO, scoped ARM64 vDSO link flags to its shared-library target.
  Enabled Samsung snapshot, reset/extra info and regulator/frequency logs
  required by the diagnostic logging configuration. First compile of BPF
  sources passed; unresolved driver/logging errors are being repaired before
  any compiled image is installed.
- BPF probe v2 now provides a valid CGROUP_SOCK_ADDR expected attach type
  (INET4_CONNECT=10), and queries program info/JIT length where supported.
  Original recovery still lacks object/program info and modern maps; its
  sock-addr probe fails E2BIG with the nonzero unsupported new attr field.
  Both probes are capability diagnostics, not complete network validation.

## 2026-10-03 compiled kernel diagnostic and config provenance correction

- First complete native LLVM build finished successfully (Image + matching
  revision26 DTBH). During packaging, an exact embedded-config check failed.
  Source `kernel/Makefile` gzips arch/arm64/configs/stock_defconfig into
  /proc/config.gz instead of the build's .config. Therefore the earlier
  extracted dsack.config, including its DEFEX/JIT/LZMA flags, **is not reliable
  evidence of the published binary's build options**. Its equality to stock
  options was caused by this source behavior, not by an observed runtime test.
- Corrected config_data.gz dependency to KCONFIG_CONFIG and rebuilt. Packer
  requires exact equality between embedded config and the supplied .config.
- Actual diagnostic .config has RD_GZIP=y and RD_LZMA unset. Packer therefore
  decompresses the pinned original TWRP ramdisk and recompresses the same
  bytes with deterministic gzip; header/boot SHA1 are updated. This avoids
  using a compression codec absent from the kernel build. Prior published
  DS-ACK/TWRP failure may involve its actual codec support, but this was not
  verified from a runtime trace and is not yet a proven diagnosis.
- Added guards to sec_dummy.c so real Samsung debug/snapshot implementations
  are selected when their configs are enabled; avoids duplicate link symbols.
  Upstream remaining stubs and one modpost section mismatch require review
  before any production/trust claim. Diagnostic compile is not a release gate.
- Corrected rebuild completed with exit0. Kernel release is
  4.9.337-portkit-diag1-G965F, Image SHA-256
  `61c7f12a16e56b88b5b1493326b7ed9b449b70e0f97431096197795f11bf7bac`.
  Actual embedded config exactly matches output .config, SHA-256
  `b5b89d8a781aff07690dccd19486aed88e579ae711741cd5793d47392cd58ce5`.
- Packaged TWRP probe (same uncompressed ramdisk, deterministic gzip):
  size50741264, SHA-256
  `50b3dbd339092ffc1b5106041d3a75862eb645d4af3e22ecb26831c199841335`.
  Packaged Android image as next diagnostic (not yet installed):
  size35106832, SHA-256
  `4bb122554530278ee896fff9c94c049587e8f2af49b21582d35d5b159b37077b`.
- Saved complete previous BOOT to
  `/sdcard/portkit-before-compiled-kernel-diag1.img`, validated old 36b7... prefix.
  TWRP probe written to BOOT with conv=fsync, new 50b3... prefix readback verified,
  installer exited0 **before** reboot. RECOVERY and userdata remain unchanged.
  Rebooted normally to test this compiled kernel with TWRP userspace.
- ADB has not returned after this probe. Screen/boot outcome is not yet
  confirmed. Requested screen status or manual return to original TWRP;
  fresh post-probe Linux log and runtime BPF tests remain pending.
- Uploaded both compiled diagnostic BOOT images and metadata to VPS inspect/;
  transfer sessions completed and file sizes match. Scripts and STATUS synced.
- Expanded the one modpost warning without rebuilding: exported
  testmgr_crypto_proc_init() references __init crypto_init_proc(); called by
  tcrypt. Recorded at compiled-kernel-diag1/diagnostic-modpost.log for later
  lifetime/config review. No evidence yet connects it to this boot attempt.

## 2026-10-03 compiled kernel diag1 result and physical relocation

- User returned to original TWRP. BOOT prefix still exactly matches 50b3...
  probe; fresh last_kmsg-compiled-diag1.txt has bootloader attempts but no
  new Linux banner for 4.9.337-portkit-diag1. No userspace/BPF verdict from
  this probe can be claimed. pmsg remains the previous 951-byte record.
- Compared startup configuration to the known booting recovery kernel.
  Diag1 disabled RANDOMIZE_BASE and thereby lost its selected RELOCATABLE
  option. Its entry code still calculates a physical misalignment in x23,
  maps the kernel with that offset, but cannot relocate absolute pointers.
- Read-only address inspection (temporarily unmasked kernel pointers):
  old recovery's Kernel code starts at physical 0x800ec000; runtime stext
  is 0xffffff800967c000. Raw Image's first branch targets offset0x1590000,
  with generic linked Image base0xffffff8008080000, indicating a0x6c000
  displacement from the expected link address. This is a specific reason
  physical relocation is needed; not yet a confirmed cause of diag1 failure.
  kptr_restrict was restored to2 (fully masked); previous reported4 is not
  accepted by this kernel's sysctl writer. No pointer visibility remains.
- Started isolated diag2 output on VPS (/home/mkla1111/s9-kernel-out-diag2),
  restoring RANDOMIZE_BASE=y, which selects RELOCATABLE=y. EFI, DTB and
  hardware configuration are retained to avoid mixing unrelated changes.
  Build script copied with LF endings after initial CRLF preflight failure.
  No diag2 image installed yet; phone remains in original TWRP.

## 2026-10-04 diag2 ready for hardware test

- Diag2 build completed with exit0; release 4.9.337-portkit-diag2-G965F.
  Actual embedded config matches .config exactly; RANDOMIZE_BASE and
  RELOCATABLE are enabled. ELF contains .rela.dyn. Source commit and DTB
  are unchanged from diag1.
- TWRP diagnostic BOOT size54607888, SHA-256
  `e8b56c57271bf58a18eb79efc6343f606277a8a5930db324dc38207dd8007a20`.
  Android companion size38973456, SHA-256
  `0d206a2a6492661497e133acbeb38e6df1d68ac9887b8ba3dd937ab7cd6c42c3`.
  Both fit the 57671680-byte BOOT partition. Neither has been installed.
- Installer requires existing diag1 BOOT prefix, saves the complete BOOT,
  and verifies the new prefix after writing before reboot is allowed.
- VPS is reachable. Local ADB currently sees no device; requested USB
  connection in original TWRP. Kernel boot and BPF runtime remain unverified.
- Device reconnected in original recovery 4.9.118. Existing diag1 BOOT
  prefix verified. Saved full BOOT to /sdcard/portkit-before-compiled-kernel-diag2.img.
  Flashed diag2 TWRP probe to BOOT; readback SHA matches e8b56c... and
  installer exited0. Rebooted normally to test the new kernel with TWRP.
- Diag2 TWRP probe booted successfully. uname release matches diag2;
  runtime /proc/config.gz exactly matches the build .config. Saved dmesg
  and probe output locally. BPF JIT enable=1, JITED_PROG_LEN=64;
  OBJ_GET_INFO, PERCPU maps, DEVMAP, SOCKET_FILTER, SCHED_CLS, XDP,
  CGROUP_SKB and CGROUP_SOCK_ADDR probes pass. SOCKMAP=-22 and RINGBUF=-1
  require further diagnosis; recovery probe runs Permissive, not an
  Android Enforcing validation. No programs are attached by this probe.
- Saved full working diag2 TWRP BOOT to /sdcard/portkit-before-diag2-android.img.
  Installed diag2 Android companion, prefix readback matches 0d206a...;
  installer exited0 before normal reboot. DTB requests SELinux Enforcing.
  Android boot outcome and loader/network behavior remain pending.
- User returned to original TWRP after diag2 Android reboot. Fresh log
  confirms Linux diag2 ran, bootstrap APEX mounted, and keystore2 caused
  critical-process abort after four failures. VINTF parsing is blocked by
  EACCES on android.hardware.cas@1.2-service.xml; keymaster registration
  fails too. Three patched vendor VINTF files had vendor_file labels,
  while platform file contexts explicitly require vendor_configs_file.
  Corrected only those three labels, checked unchanged content hashes,
  saved original label listing, then rebooted the same diag2 Android BOOT.
- Isolated diag3 build started to enable BPF_STREAM_PARSER/SOCKMAP and
  correct ringbuf backport byte/page memory-accounting mismatch. Existing
  memlock enforcement is retained. Diag2 runtime probe failures motivated
  this change; no diag3 image installed yet.
- User reports One UI startup now continues without reboot loops after
  the VINTF label correction. Host ADB still sees no device. Asked whether
  setup/home screen has appeared or only boot animation; boot completion
  and Android SELinux/network/ADB checks are not confirmed yet. Retain
  working diag2 Android BOOT while checking this result.
- Diag3 build finished exit0 and packaged locally under debug-20261004.
  Image SHA 8c9cea76d4cbcac3d5d34901a61375827d5ff638e0dbd67d0c9d31f9dddc6677;
  TWRP BOOT SHA 940b798e1e341c9def6a86523e1f62e55515b06cea439908594631a55d00f228;
  Android BOOT SHA ef7568b97b6e92bf84cd7f9c7807869eb2bdc7dd2dcd6c212451098e8a049b3e.
  Embedded config exact, DTB and relocation checked; not flashed.
- Persisted the three VINTF metadata corrections in trust_finalize overlay
  so the next ROM build keeps vendor_configs_file labels. Bash syntax check
  passed. Current old downloadable ROM ZIPs do not contain this correction.
- User clarified screen outcome: One UI Optimizing apps reaches100%, then
  Samsung text appears and remains stuck. This is not setup/home-screen
  boot completion. Host still has no ADB/Samsung USB enumeration. Requested
  original TWRP to collect fresh post-VINTF-fix kernel/pmsg/crash logs.
  BOOT remains diag2 Android (0d206a...), VINTF label corrections installed.
- Collected fresh post-VINTF last_kmsg, pmsg, recent tombstones and watchdog
  dropbox reports under outputs/debug-20261004/portkit-after-vintf. Zygote
  and system_server now start; watchdog repeatedly kills system_server,
  main thread blocked on AudioSystem.isMicrophoneMuted/AudioFlinger service.
  Vendor audio HAL exits1 repeatedly. Fabric crypto also lacks fKeymaster;
  this is a separate unresolved donor-service mismatch.
- Audio HAL is ARM32. Read-only linker --list probe on original SYSTEM
  proves missing libbinder_ndk.so. No HAL entry/constructors run in --list
  (confirmed Android14 linker_soinfo source). Existing ARM32 config also
  lacks VNDK-to-system LLNDK link and vendor lib/hw dependency search path.
- Staged legacy native libraries from embedded general_fixes assets with
  ELF32/ARM checks and SHA manifest. Minimal six-library bridge succeeds for
  audio HAL, audio.primary.exynos9810.so and audio.sec_primary.default.so.
  Kept VNDK33 libc++/binder/utils/base in use; cached alternative platform
  copies were not installed. Existing nativewindow was not replaced.
- Installed six previously absent SYSTEM/lib files: libbinder_ndk, liblog,
  libsync, libz, libvndksupport, libcgrouprc. Content hashes and system_lib_file
  labels verified; saved original ARM32 config to
  /cache/portkit-arm32-bridge-before/ld.config.arm.txt. New config SHA
  dc6eb26d450010185a9a38c178314545dd0862de72ee10fb12044c20eb343d15.
  First installer reached config chcon then returned1; reran with verbose
  chcon and explicit context checks, completed exit0 and post-install HAL
  linker probe passed. Rebooted unchanged diag2 Android BOOT for runtime test.
  Runtime audio/boot completion still pending; these fixes not yet packaged
  into the downloadable full ROM.
- User returned to TWRP after six-library boot test. New log saved under
  portkit-after-arm32-bridge; audio HAL still exits1 immediately. Watchdog
  reports in that snapshot are older (same filenames/timestamps), not new
  proof of a watchdog from this shorter attempt. Native linker dependency
  tests pass, but normal Android access/config still needs diagnosis.
- Found old ARM32 config label system_file does not have domain-wide file
  read permission. Existing platform policy grants read/open/getattr/map
  to domain for system_linker_config_file. Relabeled ARM32 config to that
  specific type, and bootstrap dir/libs to system_bootstrap_lib_file, as
  specified by platform file contexts. No new policy allow rules added.
- Added temporary /system/etc/init/portkit-boot-logcat.rc: shell-domain
  logcat writes bounded files in existing /data/local/tmp (shell_data_file).
  Verified existing init-to-shell transition and shell logcat/file access
  rules. This diagnostic RC must be removed before release packaging.
  Rebooted diag2 again for label correction and direct Android log capture.
- Added native32_compat build overlay with hashes for bootstrap linker,
  four bionic libraries, six native LLNDK bridge files and ARM32 config;
  uses corrected context types and zygote64. Full runtime remains pending.
- Next boot still has audio HAL exit1. Temporary shell/logcat service exits1
  before writing any file, including a boot-trigger retry. Saved logs as
  debug-20261004/last_kmsg-arm32-contexts.txt and last_kmsg-boot-stderr.txt.
  Kernel BUG in latter is the hardware-key hard reset hook used to return
  to TWRP, not evidence of a spontaneous kernel crash.
- Platform policy restricts system_bootstrap_lib_file to early boot services;
  hal_audio_default and shell lack access. Added four pinned ARM32 bionic
  copies in /system/lib/native32 with system_lib_file labels and pointed
  ARM32 runtime namespaces there. Prepending native32 also prevents the
  bootstrap linker from preferring bootstrap/libdl_android.so automatically.
  Read-only audio --list now resolves all four bionic libraries in native32.
  Config SHA 85777c38d54530608fb8ac8361eb0c6fd5fabd57f9170bfed23a39ee3e023f2c.
- Added temporary 1456-byte static ARM64 log launcher (no PT_INTERP/libc),
  SHA a7b95733db6dc950ec05d8b0de08100ce870bdadcdb57aaeb5145c7bc2234edb,
  shell_exec label. Captures shell startup stderr before exec and uses the
  existing shell domain. Temporary init RC creates kmsg_debug symlink for
  stdio_to_kmsg; audio HAL RC also has that temporary diagnostic option.
  Remove launcher, diagnostic RC and audio stdio option before release.
- Persisted native32 folder/config in build overlay; source-hash/staging
  dry check passed on VPS. Rebooted same diag2 BOOT for runtime verification;
  no new full ROM ZIP built and Android boot completion remains unconfirmed.
- Native32 runtime trial still has audio HAL exit1; fresh log saved as
  last_kmsg-native32.txt. Static launcher successfully executes Android sh
  and captures the real logger failure: permission denied creating files
  in /data/local/tmp. Directory owner is2000:2000, mode0771. Changed logger
  service to user shell/group shell log readproc, chowned its existing
  launcher log to2000:2000, and rebooted diag2 for bounded logcat capture.
  Current phone is in Android attempt, host ADB not enumerated. Requested
  user return to original TWRP if still stuck. Next collect with updated
  recovery-collect-after-vintf.sh /cache/portkit-after-native32-logger and
  pull that folder to outputs/debug-20261004. Logger remains temporary.
- Shell-UID logger works. Collected bounded Android logs plus generated
  linker config in debug-20261004/portkit-after-native32-logger. Exact failure
  is missing __libcpp_verbose_abort in VNDK33 libc++, required by restored
  libbinder_ndk/liblog. Read-only --list does not check relocations; dependency
  resolution alone did not validate symbol compatibility.
- Added pinned libc++ in native32 (ccae173d...) and restricted the system
  namespace's VNDK link so it cannot reuse old libc++. Config a50c3e92...;
  probe lists both isolated C++ versions. Boot log in portkit-after-native32-cpp
  confirms verbose_abort error gone for the fresh attempt, but binder_ndk now
  fails on Parcel::isServiceFuzzing missing from VNDK33 libbinder. OMX also
  lacks libEGL. Log .2 is stale from the prior attempt; filter timestamps.
- Added pinned coherent libbinder, libutils, libcutils, libbase, libapexsupport
  and libprocessgroup in native32. System namespace links only libhidlbase
  and libhardware from VNDK; vendor libraries keep their VNDK33 copies.
  New libbinder exports Parcel::isServiceFuzzing@@LIBBINDER (readelf checked).
  Config fc485285731ebf1c4409ed89e6354def00dd4332d6b5e356eeccb89f8934dcf8.
  Metadata/source hashes checked, overlay dry staging passed. Rebooted same
  diag2 Android BOOT. Runtime outcome pending; requested TWRP if still stuck.
  Collect next log folder locally as portkit-after-native32-binder.

- Binder trial reached audio HAL registration but crashed loading Samsung
  SoundTrigger: dependency audit found audio_route_missing_ctl, get_dai_link
  and direct_mixer_set_value missing. All three are exported by the existing
  Samsung /vendor/lib/vndk/libaudioroute.so (653e737a...), not tinyalsa.
  Prepending /vendor/lib/vndk in the ARM32 VNDK namespace selects that blob.
  Added the real stock SoundTrigger 2.0/default manifest with vendor_configs_file.
  Config ccd73f8b..., XML 8fc62321...; persisted in native32 overlay, dry check
  passed. No audio HAL restart seen in the next captured logs; AudioFlinger
  is running and system_server advances through phase600 and boot completion.
- Fresh logs in debug-20261004/portkit-after-vendor32 show repeated framework
  crashes at 16:09-16:11: SyntheticPasswordManager.verifyChallenge receives a
  null synthetic password after AEADBadTagException from decryptSpBlob.
  Existing user0 protector files date Oct2; locksettings DB integrity is OK.
  This is the current boot blocker. Graphics ARM32 EGL/ui are still missing
  for OMX/camera; a 12-file dependency closure is staged, NOT installed.
- Source audit found upstream exynos9810_device_stack unconditionally replaces
  createSpBlob/decryptSpBlob with software-only AES. Original S731B donor
  methods use Keystore protection plus the application-id encryption layer.
  Restored exactly those two donor methods in a separate diagnostic services
  JAR. Only classes.dex changes; classes2.dex and other original entries remain
  byte-identical. Apktool assembly and ZIP CRC checks passed. New services.jar
  SHA 4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f.
  Installed with root:root0644/system_file and saved prior JAR + key state to
  /cache/portkit-keystore-before and locally debug-20261004/portkit-keystore-before.
  No user data reset or lock-state deletion. Keystore backend/security level
  and ability to decrypt existing keys must still be verified at runtime.
  Persistent zzzzzzzzzzz_keystore_protection overlay restores these methods
  after upstream mods; donor bodies have pinned hashes, shell syntax checked.
  Rebooted unchanged diag2 kernel with the restored methods; awaiting result.
- Trust audit pending: captured BPF loader reports kvers504012e (5.4.302),
  whereas the actual compiled/running diag2 kernel is 4.9.337. Real map/program
  creation appears in logs, but version mismatch must be traced before release.
  No fabricated BPF-success or kernel-version settings were added in this repair.
  Strict neverallow compilation, normal Android ADB and full functional checks
  remain unmet; old downloadable full-ROM ZIPs do not include current repairs.

- User returned to TWRP after Keystore restoration. Fresh 16:24-16:28 logs in
  debug-20261004/portkit-after-keystore-protection now report INVALID_KEY_BLOB
  from the backend, propagated by the real donor decryptSpBlob. No software-only
  or null-result fallback is restored. Cached user0 keys and encrypted app
  preferences still fail. This does not prove the old keys are unrecoverable.
- Actual phone VENDOR has only software KM4 (service SHA bb44d8c5...), with no
  KM3 service or HIDL implementation and only 4.0 in the VINTF manifest. Upstream
  README describes both backends; the existing flash image lacks the KM3 files.
  Before considering a data reset, restored the legacy KM3 service + 64-bit HIDL
  implementation. Its libraries are scoped to /vendor/lib64/keymaster3 using
  LD_LIBRARY_PATH in its RC, preserving all existing KM4 shared files.
  Existing star2lte keystore.mdfpp.so content was already correct (9f3f1567...).
  Private helper/McClient/keymaster2 libraries come from the same embedded legacy
  assets. VNDK33 libcrypto and other generic ABI libraries remain in use.
- Installed 14 staged files with pinned hashes, executable hal_keymaster_default_exec
  and RC vendor_configs_file metadata. Main manifest now declares both 3.0/default
  and 4.0/default; SHA 401a693508e7acffbf2138a4bea72ae41fc77b0dc4c3685a91dc49d64f90881a.
  Saved prior VENDOR files and added-file list to /cache/portkit-keymaster3-before
  and locally debug-20261004/portkit-keymaster3-before. No new EFS actions, key-state
  deletion or user-data reset. Temporary KM3 stdio_to_kmsg diagnostic must be
  removed before release.
- Read-only linker --list passes for KM3 service, HIDL impl and keystore module.
  ELF dependency union audit finds no missing strong exports for impl/module;
  namespace/version compatibility and actual security level remain runtime gates.
  Persistent zzzzzzzzzzzzz_keymaster3 build overlay prepared, with a release RC
  omitting diagnostic stdio. Same diag2 BOOT rebooted for KM3 runtime trial;
  user asked to report home/setup success or return TWRP if still stuck.

- KM3 trial collected at 16:41: logcat files remain from the prior 16:24-16:28
  trial. New last_kmsg shows KM3 exits1 immediately and is repeatedly restarted
  by hwservicemanager. Keystore/vold wait before post-fs-data/boot; no new
  system_server run or proof of INVALID_KEY_BLOB after adding KM3 yet.
  Hard-reset-hook panic at139s is the manual return to recovery.
- Added temporary post-fs logcat collector to /cache/portkit-early-log,
  shell UID with supplementary cache/log/readproc groups. Private diagnostic
  directory labeled shell_data_file; static wrapper changes only its log path,
  SHA52ef9757b6e76adfef40763b7933aa0f1764e0e83a38b19c578b81b918aff081.
  No policy permissions added. RC/launcher are excluded from release overlay
  and must be removed before packaging. Rebooted for a short early-log trial
  to capture actual KM3 failure before normal /data log collector can start.

- User confirms latest KM3 trial now hangs at early Samsung logo, not the
  previous deeper optimizing/framework stage. Fresh last_kmsg proves early
  logger exits125 and creates no cache output, while KM3 repeatedly exits1.
  New Android logcat is not available; previous files are stale.
- Switched temporary post-fs logger output to existing /data/local/tmp;
  USERDATA is already mounted in early fs. Wrapper path-only patch SHA
  ee7d4debb8dded58c938d96b1d7b85b6b12cd70a2ec358349675eb0ab90366ed.
  Labels/owners confirmed, prior diagnostic files saved under cache.
  Rebooted same BOOT/VENDOR for capture; no policy or key/data changes.
- Read-only service disassembly confirms return1 branch when passthrough
  IKeymasterDevice::getService(default,true) returns null. Need logcat to
  distinguish HAL loading/namespace failure from device backend failure.

- Fresh early /data log capture succeeded (09:57-10:02), 2.24MB, saved under
  debug-20261004/portkit-keymaster3-data-log. KM3 dlopen explicitly fails on
  missing EcKeyFactory::CreateEmptyKey from global /vendor/lib64/libsoftkeymasterdevice.so,
  proving the private library selection did not apply to the actual HAL load.
- Patched DT_RUNPATH=/vendor/lib64/keymaster3 on 13 KM3-scoped ELFs with
  patchelf0.19.1; original DT_NEEDED preserved and RUNPATH tag verified.
  New serviceSHA1ff0db6bb16735fe3fcc9d63aa380e67e2475519a7a75c39d3dac1e072330627;
  implSHAa64c18acf0a8ab4220a00c638144a8fb853fb801305bb0f2a499d3a9acb5f75d.
  Removed LD_LIBRARY_PATH from RC. Keymaster4 service hash remains bb44d8c5...
  Prior files backed up on cache and locally portkit-keymaster3-runpath-before.
- Safe linker --list with empty LD_LIBRARY_PATH passes for service/HIDLimpl/
  keystore.mdfpp; all KM3 private helper libraries resolve to keymaster3 dir.
  This skips entry points/constructors and is not proof of runtime registration.
  Rebooted unchanged diag2 for actual trial; user asked to return TWRP if stuck.
  Persistent overlay now includes hash-pinned patched ELFs, no patchelf required
  at build time; no changes to lock-state, userdata, EFS or SELinux permissions.

- Fresh RUNPATH trial returned to recovery. Early/normal logs 10:06-10:08
  show system_server and SystemUI run again; keymaster_tee process990 invokes
  TEE operations. Legacy load failure is resolved. Framework now crashes on
  donor decryptSpBlob with backend INVALID_KEY_BLOB for old user0 protector.
  Read-only Keystore database integrity OK:24entries, old SP key has OS150000
  and patch202508, securitylevel1; no data or lock state removed.
- Audited Duhan ZIP KM3 service/impl/helper/device blobs against restored
  source: hashes match. All28 star2lte mcRegistry TA files match actual VENDOR
  byte-for-byte (phone has33files). No TA/EFS modifications made.
- Installed temporary normal-Android-only Java Keystore probe (3KB JAR),
  SHA b9264f072b4f8451342621bb99b4d49d1187131c06ea969109a8b2100fcc93bc.
  It creates one uniquely named shell-UID AES256/GCM key, reports security
  level and encryption/decryption roundtrip, and deletes only that generated
  diagnostic alias in finally. It never reads/deletes existing user keys.
  Trigger on boot using shell static launcherSHA5b66f6fc85cb9f2f92b004bdcb0967afdbe21f7062dc30be5f3c16af6e749f1e.
  Output /data/local/tmp/portkit-keystore-test.txt. Probe RC/wrapper/JAR must
  be removed before any release. Rebooted for diagnostic; runtime result pending.

- First diagnostic fresh key generation succeeds and KeyInfo reports
  securitylevel1/insideSecureHardware=true, but encryption init fails
  KEY_REQUIRES_UPGRADE(-62) even after backend upgrade. Own diagnostic key
  cleanup succeeds. This demonstrates a current runtime/configuration issue
  beyond old user keys; data reset is not justified by these results.
- Added read-only authorization OS/version tag reporting in probev2; enlarged
  early log rotation to16MB*5 at portkit-keymaster-config.txt to retain startup
  configuration lost in prior small rotations. v2JAR SHA
  17b285a193811276b6f2ba23a0e5998d925894875aa9b156f7f88e49c29a83ce.
  Original v1JAR/collectorRC saved in cache. Rebooted unchanged core for capture.

- Probev2 confirms new hardware key metadata OS100000/patch202203, while
  Android system is16/2026-08. Startup log proves KM3 registers TEE, then
  nwd_configure buildtype=user cannot open /vendor/tima_measurement_info.
  New-key begin returns-62; upgrade returns0 but repeated begin still-62.
  Captured complete startup logs in portkit-keymaster-config-result.
- Testing standard userdebug build type to use developer configuration path
  for this custom ROM with ro.debuggable=1 and adbroot already requested.
  Only build.prop ro.build.type user->userdebug changes; exact-byte diff
  verified, prior property file backed up on cache and locally.
  Newbuild.prop SHA41456bf1a760554477cb6d68e42f9b552ef9a78ff89c0a7d54a18c0423685405.
  No TA/measurement fabrication, no crypto or policy bypass, no key reset.
  Same diag2 BOOT/core rebooted; probev2 result pending.

- userdebug trial logs prove that path was exercised but new key still
  reports OS100000/patch202203 and begin-62. userdebug alone does not fix it.
- Found exact mismatch in actual BOOT header: os_version44=0x14000163
  (Android10.0.0/2022-03), matching hardware-key metadata. Diagnostic packer
  retained stock template OS field while replacing kernel/DTBH.
- Backed up full57,671,680-byte BOOT on device and locally, SHA
  381f3395bff1d74810754d34b5c50b9f35382ee55815f5a435c1cb6e520bced2.
  Patched only field44 from actual SYSTEM release16/securitypatch2026-08-05
  to0x200001a8. Only offsets44,47 differ; kernel/ramdisk/DTB unchanged.
  New38,973,456-byte payloadSHAa48e442a33063051adb3cd84b1eeff89b68f65f96415033b2a6b01ef8494b633;
  whole-partitionSHA421a6682e7e6327d960eff26914483f5d45fa475d98c2e6da3695e3e290b18d3
  verified after flashing. Restored buildtype=user original property file
  SHA4d0e2531... so trial isolates BOOT metadata correction. No data/key reset.
  Rebooted with existing probev2; actual TEE/crypto result pending.
- Fixed diagnostic packer: Android output now requires explicit
  --system-build-prop and encodes OS metadata from that file; records before/
  after fields and source hash. Recovery mode untouched. Still no release gate
  claims or full ROM repack; normal Android USB ADB remains unverified.

## 2026-10-05 - First SystemUI boot; Knox Guard 3010 and ADB pending

- User confirms SystemUI now boots, then shows Knox Guard phone-locked 3010.
  Recovery ADB available. Collected last_kmsg and 94.6 MB diagnostic files in
  outputs/debug-20261005 (including older rotations; filter by Oct5 timestamps).
- Hardware Keystore probe confirms OS160000/patch202608, securitylevel1,
  insideSecureHardware=true, AES/GCM roundtrip PASS and own-alias cleanup.
  The BOOT OS metadata repair fixes the reproducible fresh-key upgrade failure.
- Current Oct5 boot reaches BOOT_COMPLETED. KnoxGuardSeService calls absent
  vendor.samsung.hardware.tlc.kg.ISehKg/default; TA state errors -1/-1006.
  Framework checkKGClientIntegrity reports signature/system/enabled/version
  checks all true, then KG client requests remote-lock with message3010.
  Thus 3010 alone does not prove APK version mismatch is the actual root cause.
  Samsung documents3010 as invalid KG client version; newer SE backend versus
  retained S9 vendor is a concrete compatibility gap. Enrollment not established.
  No KG lock-state/client data/EFS/TA modifications made.
- ADB fails before the KG lock: authentication socket Permission denied,
  read/set property denials and TCP5555 fallback instead of USB. Production
  plat policy contains120 direct adbd allow rules and no direct su allow rules.
  Root ADB switches to su per APEX RC; this is the leading separate hypothesis.
- Backed up system init.usb.rc in cache and locally; changed only root label
  su->adbd (afterSHA5103bb9f625b88e3a9d5efae57260378c58e8a70fd3f337815a82e82be4213d3).
  Hash/context verified, remounted SYSTEM read-only and rebooted. No USB ADB.
  Offline extraction confirms actual adbd APEX /etc/init.rc overrides this
  system service and still selects su. Removed ineffective release overlay.
  Next diagnostic: restore original RC and run shell ADB (service.adb.root=0)
  to isolate root-domain errors without changing Knox Guard restrictions.
- Stock G965 services.jar has legacy KnoxGuardService, unlike donor SeService;
  decoded read-only in VPS inspect/g965-services-original for API comparison.
  S731 KG HAL uses libteecl and /dev/tzdev; S9 uses Trustonic. Do not blindly
  copy donor TEE drivers/TA or claim a working backend from shared API symbols.
- User returned to recovery for shell ADB diagnostic. Saved the root-domain
  trial logs (98 MB) under adbd-domain-trial/android-tmp; saved original user
  build.prop locally and in /cache/portkit-shell-adb-before. Restored original
  init.usb.rc and changed only service.adb.root=1->0, keeping ro.secure=1,
  buildtype=user, all other props and KG unchanged. Trial build.prop SHA
  a9d5f01caa479e2916f920ba2f7ef21ecd02f9888082a2634916dc2e402216b8.
  Verified hashes/context, remounted SYSTEM read-only and rebooted. No USB
  ADB enumeration during first60s. New runtime logs pending next TWRP return.
  This is diagnostic only; root ADB remains requested/optional and unresolved.
- Decoded stock G965 service uses real KnoxGuardVaultManager/VaultKeeper;
  current donor contains VaultKeeperService but only Se KG implementation.
  Any compatibility restoration must preserve genuine backend state/checks,
  verify Binder/API/JNI closure and client compatibility. No blanket deknox,
  fake unlocked state, lock removal or data reset performed.
- Shell ADB trial returned to TWRP; captured103.7MB in shell-adb-trial.
  Latest startup10:30:59 still authentication socket/property Permission denied
  and TCP5555 fallback, before KG lock. Fresh TEE roundtrip still PASS. Root
  label hypothesis alone is unproven; need actual daemon UID/domain snapshot.
- Added temporary read-only normal-boot USB snapshot (shell/log/readproc):
  records only selected USB/ADB/KG props, daemon UID/domain/caps, socket/FFS
  labels, UDC state at0/10/30/60sec. No device IDs/account contents recorded.
  LauncherSHA9c94f21c2252ea6f234e8b34573340c96c46bbdc7ce53e4da173d3189f85bc58,
  installed bin/portkit-usb-snapshot-wrapper, etc/portkit-usb-snapshot.sh,
  etc/init/portkit-usb-snapshot.rc with verified labels; exclude from release.
  Output /data/local/tmp/portkit-usb-test.txt. Rebooted same shell-ADB/core/KG
  configuration; user asked to wait1min then return to TWRP for capture.
- Read-only stock VaultKeeper audit: all13 JNI declarations exactly match
  donor VaultKeeperService. Hash/dependency manifest11 source files saved
  outputs/debug-20261005/vaultkeeper-stock-audit.json and VPSinspect equivalent.
  Correct stock S9 chain: libvkjni -> libvkmanager -> HIDL1.0 HAL -> vaultkeeperd
  -> libvkservice -> libMcClient/Trustonic. Not installed or runtime verified.
  Existing port patch intentionally removed N770 VaultKeeper2.0 because its
  trustlet failed on S9; this does not establish stock G9651.0 compatibility.
- USB snapshot confirms actual runtime ro.secure=0/service.adb.root=1 and
  UID0/domain su, despite temporary SYSTEM props1/0. Leading domain hypothesis
  confirmed, but earlier shell trial did NOT exercise shell ADB.
- Found real overrides: VENDOR/build.prop ro.secure=0 and accidentally parsed
  /vendor/etc/init/init.recovery.samsungexynos9810.rc on late-init sets adb.root1.
  Saved both under /cache/portkit-vendor-adb-config-before and locally. Changed
  vendor ro.secure to1 (SHA62c4b191b224ffeed21b115b6bf6586bc5beed33231194ef3982d01621ce7861),
  preserved recovery-only RC under .rc.recovery-only extension (hash546adb39...),
  corrected vendor/build.prop label to vendor_file. SYSTEM remains shell trial
  root0. Real RECOVERY/BOOT/data/KG unchanged. Rebooted for actual shell test.
- Added diagnostic-only auto-return: when snapshot service stops and Android
  boot_completed1, init reboots recovery. USB still not enumerated from PC after
  polling; new snapshot/recovery return pending (user asked for screen status).
- Staged persistent13z android_init_scope overlay to align ro.secure1/root0
  across property sources and keep recovery RC out of Android *.rc parsing.
  Normal Android ADB/root support still unverified, no release claims.

## 2026-10-05 - Normal Android USB ADB works; connected Duhan reference

- Final source-scope fix moved the recovery RC entirely outside vendor/etc/init.
  Changing its filename extension had not excluded it: actual Android init
  parsed it anyway. Also corrected ro.secure=0 overrides in both vendor dlkm
  property files. SYSTEM defaults to service.adb.root=0, secure=1.
- Normal Android target serial<serial-G965F> enumerated as device; shell
  UID2000 and adbd domain u:r:adbd:s0, SELinux Enforcing, boot_completed=1.
  USB config sec_charging,adb. Fresh TEE AES/GCM roundtrip still PASS.
  Latest logs: outputs/debug-20261005/source-scope-trial/android-tmp;
  snapshot: portkit-usb-after-source-scope.txt. Root ADB is still unresolved.
- Diagnostic auto-return now uses valid setprop sys.powerctl reboot,recovery
  and successfully returned to TWRP. This temporary trigger MUST be removed
  before long normal-boot tests and from the release image.
- Donor KG APK code identifies a separate precise compatibility check:
  utils/e.m() reads ro.product.first_api_level; SystemIntentReceiver and
  SelfupdateReceiver call processors/f.a() for positive values below30;
  that method requests code3010. The target vendor truthfully reports26.
  Thus framework integrity version=true does not rule out this client check.
  Do not falsify launch API or bypass this check. New donor Se backend is
  also missing from S9 hardware. Genuine enrollment state remains unknown.
- User connected a Duhan reference phone: serial<serial-reference>, physical
  SM-G965N from bootloader/em.model, same Exynos9810 but different regional
  model from target SM-G965F. Every ADB command must now specify a serial.
- Reference runtime is Android15/SDK35, kernel4.9.337 DS-ACK, Enforcing,
  shell ADB secure1/root0/debuggable1/adb.secure0, first_api_level29.
  Keymaster3, Trustonic and Keystore run. KG client package is absent;
  no Knox Guard Binder service or VaultKeeper HAL/daemon appears, and
  vaultkeeper.feature/native both0. Java VaultKeeperService does exist.
  Reference is not evidence of functioning genuine KG hardware enforcement.
- Pulled only reference services.jar/libvkjni/libvkmanager for offline audit;
  no reference root request, reboot, flash or app/secure-state access.
  Read-only serial-pinned script compare-connected-roms.py saves results to
  outputs/debug-20261005/reference-duhan/connected-roms-audit.json.
  Some reference vendor hashes are denied to shell; do not call those files
  missing. Recovery runtime props belong to TWRP, not normal target Android.
- Existing repaired target remains mounted read-only in TWRP. No new release
  ZIP or KG/client/state changes have been made during this comparison.
- Decoded reference services.jar using built out/tools/bin/apktool. Pinned
  inputSHAbe58f8cea801a2a03ec608172f46b46ba0288edd7139ac796f8933a8caac190d.
  SystemServer line10147 StartKnoxGuard is preceded by unconditional goto
  :goto_59, whose destination line10180 is beyond KG registration. Reference
  therefore deliberately skips the KG service despite retaining Se classes.
  Native VaultKeeper manager still depends on AIDL V1, not stock S9 HIDL1.0.
  All13 VaultKeeper native declarations match Duhan/stock/core, but that alone
  is not proof of functioning TEE backend. Offline audit is reproducible with
  scripts/audit-duhan-framework.py; saved duhan-framework-comparison.json.

## 2026-10-05 - Genuine stock VaultKeeper 1.0 backend restored

- Installed hash-pinned original G965F VaultKeeper daemon/HIDL1.0/JNI/private
  dependencies. Executable code sections unchanged; private manager SONAME,
  DT_NEEDED and RUNPATH metadata only. Private SYSTEM path lib64/hw/vaultkeeper1
  satisfies the actual system linker namespace. The first arbitrary lib64 path
  failed the loader gate and was fully rolled back before boot.
- Actual linker closures passed strong versioned symbol audit. Normal Android:
  daemon/HAL UID1000, vaultkeeperd domain, SELinux Enforcing, TAret0 and SERVICE
  READY. JNI support1; existing Keymaster TEE AES/GCM probe still PASS.
- Read-only temporary system_server probe: legacy KnoxGuard isInitialized=false
  with genuine CHECK_CLIENT_REGISTERED/CHECK_INITIALIZED TAret0. KnoxGuard2
  query is ACL-denied (-4); its enrollment state remains UNKNOWN. Rampart is
  unsupported by the original ACL. No ACL, launch API, secure-state edits.
- Probe removed in TWRP: services.jar restored to SHA256
  4dacab1ab03dd19c1498f89de6180234f67ac56fa67d484db0249c94f0977b6f.
  Snapshot auto-return trigger stays disabled. Normal shell ADB and Android
  boot_completed1 were verified during the probe. Donor KG3010 remains.
- Current native backend trial remains installed with rollback at
  /cache/portkit-rollback-vaultkeeper1.sh. Global donor AIDL libvkmanager remains
  unchanged; Bluetooth still needs compatible VaultKeeper integration.
- Original G965F KG APK, donor KG APK and current framework-res have the same
  verified Samsung signer SHA25634df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42.
  Donor Se integrity requires client version>=300000000; stock S9 client is
  231600000. Therefore old client alone is NOT a valid replacement. Preserve
  version/signature/auth checks; restore a genuinely compatible coupled stack.
- Offline additive framework SDK candidate preserves existing Binder IDs1-42,
  appends13 legacy APIs at43-55 and includes six original Vault classes. This
  candidate is not flashed; service implementation/network compatibility gates
  are outstanding. No new release ROM ZIP is ready.
- Evidence: outputs/debug-20261005/vaultkeeper-state-probe-log.txt,
  vaultkeeper-state-probe-runtime-complete.txt and vaultkeeper1-symbol-audit.json.

## 2026-10-05 - Offline SDK gate and next hardware trials

- Restored non-probe services.jar hash4dacab1a... in TWRP; automatic recovery
  return stays disabled. Fresh normal boot confirmed boot_completed1, shell
  ADB, Enforcing, Bluetooth ON/zero crashes. KG3010 is still reproduced.
- Additive legacy framework SDK assembled successfully. Repacked only
  classes6.dex; every other entry remains byte-identical. SDK candidate SHA256
  98de67b9181ea9a9ea4f7714022c98ca5530229d3049234e33542176623f294b.
  Not installed: no paired service with modern policy hooks is validated yet.
- Improved member audit indexes59704 classes including Connectivity APEX and
  follows inheritance. getActiveLinkProperties is present. Concrete non-Java
  blocker: INetworkManagementService.setKnoxGuardExemptRule(Z,String,int).
  Donor netd/OemNetd also lacks that symbol string; no substitute network
  implementation or fake successful API was introduced. Standard Java
  inherited Throwable entries remain outside this static audit's scope.
- Saved reproducible14z vaultkeeper1 build overlay locally and on VPS, copied
  to UN1CA/mods. Twelve pinned assets, correct contexts/private directories;
  release RC excludes stdio diagnostics. bash syntax gate PASS. The backend
  has runtime evidence, but this does not validate the entire KG frontend.
- Bluetooth native candidate preserves all executable sections and changes
  only NEEDED(libvkmanager_s9.so) and private RUNPATH. Original hash97853261...,
  candidate203f91d7.... Four required manager exports exist. First loader
  attempts lacked real ART/statsd/i18n APEX libraries and were rolled back
  before boot. After adding the exact APEX libraries to isolated probe root,
  linker --list succeeded. Whole strong-symbol audit is NOT complete yet.
- Current target has Bluetooth candidate installed for loader gate; no Android
  boot was initiated with it. Recovery rollback script:
  /cache/recovery-rollback-bluetooth-vaultkeeper1.sh; original backup at
  /cache/portkit-bluetooth-vk1-before/libbluetooth_jni.so. Next target action:
  complete the symbol audit or restore this original before other trials.
- The target archive /data/local/tmp/portkit-bluetooth-vk1-symbols.tar.gz has
  size13612733/SHAa2ecc814686db54bf323cebc6ee71c1a1f8f0a641533327c604c37ad81c6eb71.
  Local/VPS copy was truncated when TWRP ADB dropped; it MUST NOT be treated
  as valid. Retrying split pulls also dropped after the first1MiB. ADB35
  server was restarted, then switched to37.0.1 at C:/adb. Normal Android ADB
  had worked; recovery USB transfer remains unstable.
- PC now sees Duhan reference<serial-reference> only via ADB; target composite
  USB<serial-G965F> still appears in Windows PnP. Asked user to keep target
  in TWRP and unplug/replug its cable; response pending. Every device command
  stays serial-pinned. No reference mutations.
- SDHMS crash is NPUStateMax null supported-frequency array (M1.r/w).
  App rewrites floating-feature SIOP filename ssrm_default to S25FE
  siop_r13s_s5e9945. Prepared one-feature generic profile candidate:
  SIOP_POLICY_FILENAME=siop_default, app's original generic CPU/GPU/charging
  and thermal controls retained. Input floating_feature SHA4a0d0a25...,
  output24a291f1.... NOT installed/runtime-verified; no APK/signature edits.
- Additional current crashes: fabric_crypto lacks Fkeymaster hardware service,
  Bixby onboarding missing ComponentResult. No fake hardware crypto added.
  ROM release remains incomplete; no fresh ZIP produced.

## 2026-10-05 - SIOP runtime fix and Bluetooth trial

- Recovery bulk USB reads remain unstable. Recovered the small actual closure
  listing and hashes instead; rehydrated all82 ELF files from exact matching
  build/APEX assets on VPS. Hash gate ALL_TARGET_HASHES_MATCH. Strong symbol
  gate PASS_STATIC_CLOSURE_NOT_RUNTIME, including genuine Bionic global-symbol
  fallback; no symbol version or namespace permission modifications.
- Restored original Bluetooth JNI before the SIOP trial. Generic SIOP selector
  siop_default installed, XML SHA24a291f1f2048d2946babac2fe35a666ca5e99dfc7ece911622f8b2cd78790b0.
  Fresh boot_completed1, Enforcing and shell ADB verified. SDHMS PID3788 stayed
  alive more than5minutes without the NPU crash. Thermal HAL2.0 reported actual
  AP/BAT/USB/SKIN readings. This is basic runtime evidence, not thermal stress
  certification. Donor KG3010 remains unchanged.
- Saved15z siop_generic build overlay locally/VPS/UN1CA mods; exact output
  hash and idempotent rerun gate PASS. No APK/signature/thermal HAL changes.
- Bluetooth candidate SHA203f91d7652de90cc8de2b5c7746e347642655d05b4d5649fdb44f87e63f817d
  installed from verified cached payload and boot trial started. Runtime gate
  pending; original backup and rollback script retained in cache. No reference
  phone changes. Camera80500/Bixby/fabric_crypto issues remain. No release ZIP.

## 2026-10-05 - Bluetooth rejection / truthful core version / Camera UI trial

- Normal Bluetooth trial reached genuine HIDL1.0 Trustonic BT vault reads
  TAret0, but sheltered writes were rejected TA-20029(permission denied,
  custom kernel). One process restart observed. Original JNI97853261...
  restored and verified. Candidate is rejected for release, no ACL bypass.
- Fixed identity generator: OneUI version must follow the installed S25FE
  core80000(SEM3601/SEP170000), while public model can remain S26+. Previously
  S26+ value80500 was copied and Camera8.0 rejected it. Added16z core_version
  build overlay and regenerated identity on VPS. Target build.prop hash
  fec737d0e580b7234f3b2643fad19f3b0180375a96d71cdd6ce2d6bd216a4722.
  Fresh normal boot verified80000/boot_completed1/Enforcing/ADB; no80500 crash.
- Camera HAL crashes were traced to absent ARM32 libui.so in system namespace.
  Staged15 missing private UI dependencies(974161bytes). Both actual linker
  --list roots(libnativewindow and camera.exynos9810) passed without executing
  Android entrypoints. Rehydrated82 actual ELF files by exact device hashes;
  strong versioned symbol availability gate PASS_STATIC_CLOSURE_NOT_RUNTIME.
- Installed15 files in existing /system/lib/native32 without changing namespace
  permissions or existing files; boot trial started. Runtime camera gate
  pending. Rollback /cache/recovery-rollback-camera-ui.sh removes only pinned
  newly added files. No user data/key/policy reset. KG3010 unchanged, no release.

## Camera UI runtime verified; codec follow-up

- Camera UI trial now passes HAL enumeration:3 public cameras,7 provider IDs.
  Provider PID1325 stays alive; no repeated libui crash. SDHMS PID3505 also
  stays alive; boot_completed1/Enforcing/ADB retained. Actual capture/recording
  is not tested. Saved17z camera_ui overlay(15 pinned assets) locally/VPS/mods.
- Remaining OMX failure: libFrucSSMLib needs absent32-bit public EGL/GLES
  wrappers. Prepared14 missing files plus four normal public NDK exports on
  existing vendor->system links. No private service, AIDL or TA ACL change.
  This is an offline candidate; loader/symbol/runtime gates are pending.

## 2026-10-05 - Verified OMX runtime; KG3010 priority and offline paired candidate

- OMX/EGL gates completed: actual loader lists and94-file strong-symbol audit
  passed. Installed14 pinned ARM32 files and four public EGL/GLES exports;
  current ARM linker config SHA41c14cf5eb556c3ab8cba39d2a4a5a026218b218357fa8f8eb6b79026a4b1459.
  Genuine Exynos OMX explicitly decoded all12 AVC frames(320x240), EOS true,
  CRC32 1462296524. PORTKIT_EXYNOS_AVC_DECODE_PASS. No encode, DRM or stress claim.
  Saved18z omx_egl overlay locally/VPS/UN1CA mods. Camera enumeration still works;
  one Camera SIGPIPE was caused by piping diagnostics into head, not a spontaneous
  camera crash. Capture/recording remain untested.
- User selected modern Bixby off while preserving app data. Installed the one
  feature flag change, XML SHAe86a89afc6dad130f45705b1a70c83d5e03194f56ad4196700b08041985985f1.
 19z bixby_off overlay saved locally and uploaded to VPS overlay directory.
  Copy into active UN1CA mods/syntax gate is pending after SSH interruption.
- User explicitly prioritized KG3010. No further optional driver trials.
  Current target<serial-G965F> remains in normal Android, boot_completed1,
  Enforcing, shell ADB, knox.kg.state=Error. Reference<serial-reference> is read only.
- Read-only Binder probe on the real phone returned service version170000001,
  isKGAllowADB=true, isKGAllowDO=true, isVpnExceptionRequired=true. Genuine
  launch API26 and absent ro.boot.kg.bit were recorded. This is not an unlock
  test or proof of unenrollment. No state/lock/auth/reset method was invoked.
  Evidence: outputs/debug-20261005/kg-policy-read-runtime.txt.
- Decompressed original and donor netd mini debug symbols. Original KG exemption
  is IPv4 then IPv6 ip rule add/del, exact UID range, lookup ifindex+1000,
  priority1000. Donor runKnoxRulesCommand command0/1 is the corresponding real
  routing endpoint, retaining CONNECTIVITY_INTERNAL and native NETWORK_STACK
  permissions. Firewall endpoint is not an equivalent replacement.
- Offline LegacyKgNetworkBridge compiled. It is not installed/executed. Native
  returned-string versus child exit-status/readback semantics still need a gate;
  this must not be assumed to guarantee successful rule changes.
- Offline paired service candidate compiled successfully from actual current
  services4dacab1a...: built JAR SHA9c985509133bacfd7c333a36b4365b80a2261d8fc7a6a88e9a6a7802e2cc398c.
  Seven stock S9 frontend classes isolated under legacy namespace;24 original
  frontend methods delegated.31 modern policy/TA methods remain text identical.
  Legacy IntegrityUtil/Utils differ only in namespace, retaining signature,
  permission and secure-state checks. This does not make unsupported modern
  hardware TA calls functional. No candidate JAR or old APK was flashed.
- Paired member audit indexes63483 classes, including2788 selected frontend,
  SDK and original-client classes.94 method and1 field references are unresolved
  in the present partial index: many are missing Java/APEX index coverage.
  Two concrete legacy SDK overloads need investigation:
  completeLocking(String,String,String,String,boolean,boolean,Bundle)boolean;
  completeLocking(boolean,byte[],byte[],String,String,String,String,boolean,
                 boolean,Bundle)byte[]. Do not discard Bundle parameters or
  assume an Android10 branch remains unreachable on Android16.
- Candidate remains NOT_FOR_FLASH. Required remaining gates: complete member,
  field/access/reflection coverage; receiver registration on Android16; current
  app data compatibility; exact network operation outcome; paired payload and
  recovery rollback; actual secure backend/runtime validation. Updated staging
  script preserves every JAR entry except classes2.dex, but that final repack
  has not run yet after the SSH interruption.
- Samsung current docs specify manufactured Android11+ for current KG. Its
  November2024 announcement ends new KG Client1.0 enrollments in April2025,
  while preserving support for existing enrollments until service period ends.
  Sources recorded in outputs/debug-20261005/KG3010-progress.md. Restoring a
  legacy frontend is not proof of modern cloud eligibility.
- VPS100.89.102.51 SSH briefly reconnected and compiled the candidate, then
  again timed out; Tailscale ping also got no reply. User was asked to check
  VPS power/network. No running compile process remains. Local scripts/audit
  summary are preserved. No fresh ROM ZIP, no DATA/EFS/key/lock-state reset.

## 2026-10-05 - S10 source closes SDK gaps; KG compatibility v2 boot trial

- VPS reconnected. Bixby19z syntax and active UN1CA mods copy completed.
- Read-only stock-ROM S10 reference RF8M31W913R: SM-G973F, Android12/OneUI4.1,
  G973FXXSGHWC1, launch API28. Pulled framework/services/KG APK and matched their
  device SHA256. Unlocked boot/warranty1 reference; no AVB-certified snapshot claim.
- Authentic S10 SystemServer selects old KG frontend below launch API30; its
  Vault SDK selects KG1 below API29. Actual S9+ API26 retained. Six authentic S10
  SDK classes supply both missing customer-app Bundle overloads. Original secure
  calls/serialization UID/old fields preserved; added old-signature null-Bundle
  wrapper. S9 and S10 original KG APK classes.dex match exactly.
- Framework paired candidate SHA1a1178c9b2220c744be87870234f102738e4cc3fc993ef5ac0a74759b0fdbdc5.
  Service v2 SHA76ab39d967a4952314a37dcea8339efb1d1c9fda06977e8eb3f7156f04caac68.
  Only framework classes6.dex and service classes2.dex repacked; other entries
  byte-identical. Five receiver calls explicitly preserve original exported
  contract. Network bridge verifies exact rule-count delta; native errors kept.
- V2 audit:70522 classes,2789 selected, zero missing methods/fields. Access audit:
 129454 resolved references, zero issues. Real Android16 API probe passes with
  services.jar classpath; system UID requires explicit receiver flags.
- Allowed adb root restart disconnected transport; manual recovery restored
  access. Later normal boot returned shell ADB/Enforcing, API26. Do not retry
  normal adb root as a diagnostic convenience. Initial standalone API probe
  lacked services.jar and exited on ClassNotFoundException, not system crash.
- Recovery data inspection: CE package at /data/data (user/0 bind absent in
  TWRP),100KB; only Firebase preferences/no-backup and encrypted client log. DE
  package16KB, no files. No KG_shared_pref, knoxDeviceInfo or package database
  exists to migrate. This does not establish the phone's secure enrollment state.
- Exact baseline framework/services/APK and app-data inspection archive saved in
  /cache/portkit-kg-compat-v2-before. Data archive is not an automatic rollback
  input; rollback restores code only, preserving live application/secure state.
- Transferred79.8MB payload through normal Android ADB, verified each SHA. Precheck
  passed in recovery. Recovery hash alias collision and chcon's misleading exit1
  were fixed before accepting installation. Actual file-label readback is required.
- Installed paired framework/service plus unmodified original G965F KG APK
  SHA68e2a373c5486c5cd250fd24dac3487075395185f97ceed7700524bc8e133db6.
  Postinstall hashes/0644/root ownership/system_file labels verified; SYSTEM RO.
  Phone rebooted for a controlled trial. Runtime KG result is pending, no new
  release ROM ZIP. Original integrity/signature/permission/state code retained;
  no secure state reset, fake launch API or TA ACL change.
- Evidence and precise remaining gates: outputs/debug-20261005/KG3010-progress.md,
  kg-compat-v2-installed-hashes.txt, s10-kg-v2-*-audit.json.


## 2026-10-05 - KG v2 initial runtime outcome

- User confirms the 3010 authorization screen no longer appears and is
  proceeding through setup. This is a screen outcome, not proof of certified
  trust, supported enrollment, or complete KG functionality.
- ADB observed sys.boot_completed=1, SELinux Enforcing and the authentic
  original KG APK version231600000/2.3.16 at the expected system path.
- StartKnoxGuard completed in243ms. Legacy IntegrityUtil reports platform
  signature match, system app and enabled status. The original client starts
  on the SIM-state broadcast and calls the legacy Binder frontend and real
  VaultKeeper. No matching KG NoSuchMethod/NoClassDef/VerifyError or fatal
  exception was found in the captured initial log.
- An early DevicePolicyManager warning reports Unknown admin for the original
  KGDeviceAdminReceiver during system-server startup. The client later calls
  setActiveAdmin; successful registration still needs a read-only check.
- The real TA rejects a client prenormal write with -20029, explicitly
  Permission denied (custom kernel). The SDK surfaces write prenormal/-106
  as KnoxGuardVaultException[-5]. Do not bypass this check or report a working
  authorization backend from disappearance of the screen alone.
- Existing Bluetooth modern VaultKeeper AIDL lookup failures remain visible;
  this is separate from the now-starting KG1 Java/frontend path.
- Target ADB disconnected during a subsequent read-only state check while
  the user was proceeding with setup. No reboot, root restart or mutation
  was issued after capturing the initial log. Setup completion and transport
  reconnection remain pending. No follow-up state probe succeeded.
- Evidence: kg-compat-v2-boot-package.txt, kg-compat-v2-runtime-logcat.txt,
  kg-compat-v2-installed-hashes.txt. Exact code rollback remains in recovery.


## 2026-10-05 - Post-setup audit completed

- User confirms setup/boot and basic functions work. Read-only ADB confirms
  sys.boot_completed=1, setup/provisioned=1, SELinux Enforcing. KG original
  admin receiver is active in device_policy. No new flash/root/reboot/mutation.
- Integrity checker2.2 gr.nikolasspyr.integritycheck is installed by Play Store;
  user screenshot has BASIC/DEVICE/STRONG all absent. No raw verdict JSON.
- Concrete attestation mismatch: remote_provisioning.tee.rkp_only=1 in donor
  product property, no IRPC HAL; Play Store key generation fails in RKPD
  with HARDWARE_TYPE_UNAVAILABLE. AOSP16 authentic hybrid fallback is a
  proposed compatibility repair, not tested or a verdict guarantee.
- Retained crash buffer records878 fabric_crypto aborts19:51:19â€“21:11:59,
  missing Samsung Fkeymaster; no Java fatal/ANR in retained initial audit.
- vendor.face_hal exits1; parent IBiometricsFace HIDL1.0 absent from manifest
  while child Samsung2.0 present. AIDL FaceProvider exists but no enrollment
  or authentication was tested. Exact retry count in snapshot is1939 records.
- SEM AIDL calls conflict with HIDL1.0 manifest;29001 missing-interface
  records. TUI iwd_socket missing3020 records; IMS new channel AIDL missing
  versus old HIDL2.0. Counts are log records, not all-time unique failures.
- Bluetooth manager records10 restart/crash events17:53â€“17:57; currently
  enabled=false/BLE_ON. Pairing/reconnect not verified in this audit.
- Auto Blocker is currently off, adb_enabled1/USB adb functional. Its setup
  default conflicts with always-ADB phonefarm; preserve truthful switch
  semantics and make the selected default consistent rather than silently
  overriding active USB protection. No settings changed.
- App-visible system/vendor model stillSM-G965F, not prior S26 requirement.
  Debuggable1/ADB secure0 remains requested diagnostic/phonefarm configuration;
  build labeluser/green/warranty0 or declared patch dates are not certified
  attestation or proof of actual vendor/kernel patch provenance.
- Detailed Vietnamese findings, impact, repair decisions and remaining tests:
  outputs/debug-20261005/post-setup-audit/ROM-AUDIT.md. No new release ZIP.


## 2026-10-05 - RKP/Fabric installed trial

UPDATE: persistent trial subsequently verified after reboot. User confirmed
home screen; boot_completed1, rkp_only=false, SELinux Enforcing. Fresh genuine
EC attestation (4 certificates), EC sign/verify and hardware-backed TEE AES-GCM
pass. Installed Fabric SDK returns original unavailable exception -4; daemon
and Binder absent, zero crash-buffer entries at uptime607sec. Fabric/Fkeymaster
functionality remains unsupported. HIDL4.0 shared-secret negotiation warning
(-100) still repeats, so these passes do not establish complete Keystore health.
Google Play CHECK at21:59:58 generated attestation record successfully, then
received HTTP500/DF-DFERH-01 from Integrity endpoint. User screenshot shows
GOOGLE_SERVER_UNAVAILABLE(-12): no new verdict, no established global outage.
No app-data reset and no new release ZIP. Detailed current evidence:
outputs/debug-20261005/rkp-fabric-fix/REPAIR-STATUS.md.
The earlier pending-verification text below is the historical install snapshot.



Before: authentic EC attestation fails in RKPD/IRPC with HARDWARE_TYPE_UNAVAILABLE.
Changed runtime remote_provisioning.tee.rkp_only from1 tofalse using normal shell
property access. After: genuine EC sign/verify succeeds and certificate chain
contains4 certificates. All newly created diagnostic aliases were removed.

Certificate signatures and challenge match verified outside the phone. Root
certificate DER differs from the renewed Google root, but its public key matches
the Google-published attestation root key. The legacy root subject is
SERIALNUMBER=f92009e853b6b045; Google documents continued trust for this root
regardless of its validity period. No current revocation entry matched the chain.
This is not a Play Integrity verdict or full certificate-policy validation.
Attestation reports TrustedEnvironment, keymaster version2, deviceLocked=false
and verifiedBootState=2/Unverified. These authentic values were not changed.
Source: https://developer.android.com/privacy-and-security/security-key-attestation

The persistent product property now selects the same authentic hybrid/factory
fallback. Initial normal-Android ADB read after reboot confirms rkp_only=false,
SELinux Enforcing and USB adb. sys.boot_completed was still empty in that early
snapshot; subsequent USB transport closed. User screen outcome requested.

## Fabric scope

Actual missing backend is Samsung Fkeymaster; the native daemon aborts before
registering IFabricCryptoService. DEX consumer scan found FabricCryptoLib and
KmxService (Knox Matrix/Fabric keystore/E2EE consumers); common AndroidKeyStore
is a separate path. No matching direct consumer was found in other scanned DEX.
Dynamic/JNI consumers beyond this scan remain possible.

The patch does not implement missing Fkeymaster or promise Fabric/E2EE support:
- daemon is disabled/oneshot on this target, avoiding autostart/crash restart;
- framework manifest no longer advertises an unavailable Fabric service;
- one SDK lookup method throws existing FabricCryptoException(-4) when the
  Binder is absent. Existing callers can catch a typed failure instead of null.
  Successful Binder requests and all crypto implementations remain unchanged.

Actual Android read-only SDK probe: original returns unguarded null; candidate
returns explicit backend-unavailable exception(-4). No keys or state changed.
Only classes.dex differs in the repacked JAR. Post-reboot no-crash observation,
normal boot, AES regression and installed-library behavior still need validation.

## Build integration

Overlay zzzzzzzzzzzzzzzzzzzz_rkp_fabric is saved locally and in active VPS UN1CA
mods, bash syntax checked, with pinned baseline/candidate hashes and metadata.
No new release ROM ZIP built. If trial fails, roll back exact four files and
remove/revise the candidate overlay before packaging.

## 2026-10-05 â€” extended Fabric acceptance and persistent Integrity API error

Completed 30-minute live logcat capture (1800.75sec), 31 successful samples,
unchanged boot ID, target uptime54+minutes. Zero recorded Fabric retry/crash;
crash buffer empty. Four candidate lines manually explained by two normal
KMX empty-process reclamations and two own capability probes. Runtime gates:
Binder absent, VINTF/PM feature absent, CSC false, KMX NONE, SDK unsupported -4.
Strict metadata not clean: /system/build.prop:193 ro.security.knoxmatrix=true
is a readable donor flag. Do not mark all three strict criteria clean yet;
metadata cleanup does not require porting Fkeymaster. No new backend or ZIP.

S10 stock Android12 with same app2.2 returns a verdict (user screenshot BASIC
pass, DEVICE/STRONG fail; two successful requests in ADB logs). Reference Play
Store53.3.21-31 temporarily tested on S9+ still generates attestation then gets
HTTP500. S9+ original Play53.4.34-34 restored with seven split APK hashes matching
backup, CE/DE data inode retained and original enabled setting restored. No app
clear-data, uninstall, account/secure-state reset. HTTP500 cause remains unknown.
External post-reboot public diagnostic chain audit now completed on VPS:
signatures/challenge/Google root public key/revocation checks pass; legacy root
expiry exception documented. This is not the Play request key or a verdict.

Evidence: outputs/debug-20261005/rkp-fabric-fix/fabric-soak/FABRIC-ACCEPTANCE.md,
INTEGRITY-INVESTIGATION.md, soak-review.json. Scripts saved in port-kit/scripts.

## 2026-10-06 â€” metadata fixed, SEM HIDL trial prepared

Single Knox Matrix property cleanup installed in recovery and verified after
reboot: ro.security.knoxmatrix=false, boot_completed1, rkp_only=false, Enforcing.
Fabric runtime gates remain absent/false/NONE. Exact original build.prop backup
at /cache/portkit-knoxmatrix-metadata-before/build.prop. 21z metadata overlay
synced to local/VPS active mods. No new ZIP; Integrity deferred by user.

SEM diagnosis: modern libsec_semAidl C sem_hidl_* exports call AIDL whereas
vendor implements HIDL1.0. Original stock S10 libsec_semHal has matching C ABI
and HIDL1.0 transport. Candidate replaces transport only, preserves original
frontend bytes and S9+ backend commands/statuses. Adds original vendor SEM proxy
to system namespace. Static strong-symbol/ELF dependency closure passed; no
fake AIDL/crypto/SAK/TA ACL changes. Native loader/runtime still pending.
22z SEM candidate is LOCAL ONLY, not synced to active VPS mods before validation.
S9+ ADB shell timed out after metadata postboot; target-scoped host reconnect
removed stale transport, phone has not reappeared. User asked to replug target.
Prepared recovery trial/rollback and loader-only Java probe are saved. Do not
mark SEM fixed until actual runtime checks pass. Details:
outputs/debug-20261006/metadata-sem/REPAIR-STATUS.md.

## 2026-10-06 â€” SEM transport validated, genuine TA error retained; RTL used

Guarded recovery trial installed only HIDL frontend and system-namespace proxy.
Actual framework SemService namespace loader passed (no HAL/TA calls). Runtime
registered HIDL ISehSem/default with normal system_server client; HAL PID6374
unchanged at uptime1037sec (>17min), boot_completed1, Enforcing. Two compact
main/system captures120298/133378 lines contain zero missing-AIDL SEM wait
messages (exclude own adbd text), crash buffer empty. Genuine TEE AES-GCM,
EC sign/verify and4-cert attestation regression pass; own aliases removed.
22z transport module now synced to local/VPS active mods with syntax gate passed.

Remaining genuine backend failure: mcOpenSession/trustlet ret0x6, defined
MC_DRV_ERR_UNKNOWN in matching kernel API source; ICCC check fails. UUID and
saved-tree TA hash match stock S9+; device TA hash read timed out. No TA/ACL
modification or agent reset. Normal SKMS boot reset request was denied before
native reset by existing ICCC check (source guard verified). Do not claim full
SEM/eSE/ICCC/payment support. Read-only shell HAL find denial was preserved.

User's Samsung RTL/RDB reference localhost:58986 identified SM-S942U Android16,
API36, oneui80500, qcom; shell2000/Enforcing. AIDL SEM manifest/library and Java
SemService snapshots saved; active AIDL instance absent in service-list snapshot.
No root/flash/state changes on lab. Session subsequently disconnected. Integrity
deferred; no new ZIP. Current report: outputs/debug-20261006/metadata-sem/SEM-RESULT.md.

## 2026-10-06 â€” Auto Blocker SetupWizard default OFF verified

User accepts SEM AIDL/HIDL transport as PASS; genuine backend TA6 limitation
retained in prior report. New scope: Auto Blocker default OFF with USB debugging.
SetupWizard defaults its System rampart_suw_main_on to ON when absent. Rampart
legitimately applies that selection after setup; protected Secure writes remain
restricted to trusted Rampart package. Original APKs/signatures unchanged.

23z module adds early zygote-start and boot-completed bounded oneshot shell
helper. It creates only missing user0 System rampart_suw_main_on=0 and preserves
existing0/1. No protected Secure flags/ADB enforcement override or app-data reset.
Existing requested OFF choice migrated once (System1->0, Secure main already0).
Actual device tests: missing key creates0, existing1 preserved1, requested0
restored. Recovery installation exact hashes/context/mode verified and SYSTEM RO.
Two reboot checks pass, including automatic creation from missing System key:
10:17:51 helper seeded OFF,10:18:01 preserved0. Postboot completed1, System0,
Secure main/blocked_adb0, adb_enabled1, sec_charging,adb, Enforcing. Original
Rampart/SetupWizard hashes retained. Full clean-flash setup/manual toggle were
not tested; original switch/protection code remains. No new ROM ZIP.
Report: outputs/debug-20261006/autoblocker-default/REPAIR-STATUS.md.


## 2026-10-06 — S9+ phonefarm consistency cleanup, final runtime review pending

Actual normal-app feature probe verifies unsupported Face/Bluetooth/cellular
capabilities, retained WiFi/camera/fingerprint and public API classes. RRO voice,
SMS and data false. SystemUI null-Face crash and TasManager BT crash repaired.
IMS/EasySetup user0 removal uses keep-data; IMS DE inode preserved. TUI/SKMS/
secure-folder/mPOS consumers gated; no fake backend. RIL/IMS/CP/AT/SAT services
and declarations removed for the profile. Real SM-G965F/star2lte identity and
coherent custom Android16 system/product/system_ext fingerprints installed.

Genuine KM3-only declaration/runtime replaces unsupported KM4 sharing interface.
Owned AES/EC keys made under the preceding backend still decrypt/sign; fresh AES
and normal-app AES remain hardware TEE level1; fresh attestation4 certificates.
Shared-secret retry eliminated for >15min. MARs and battery BT consumers now
check actual feature. Unsupported LPMDisable DVFS resource omitted, preserving
all other resource/hint/sysfs JSON. One orphan svcagent job removed preserving
all1041 remaining typed ABX events/opaque values.

Consumer soak926sec/16samples: stable core PIDs, Enforcing,0 Java crashes,
33.8->29.9C, all targeted HMAC/RIL/IMS/SAT/Fabric counters0. Startup app locks and
short VaultKeeper lock released. Remaining genuine warnings: original VK -106
PERMISSION_DENIED (not bypassed), missing optional health lrp node, proprietary
sensorhub IPC, old-kernel F2FS ioctl/fs-verity/trace gaps, ordinary app warnings.
Do not claim all logs clean or Google/Samsung certification.

Panel brightness actual path was generic sysfs, causing SDHMS EACCES. Installed
one leaf genfscon to existing type (no new allow rules). Same-input baseline
compilation byte-matches original policy30; new policy boots Enforcing. Final
post-label soak is on-device but PC ADB stalled; user asked to replug without
reboot. Need retrieve final logs, validate SDHMS, remove temporary diag services
and owned key probes, final reboot, then activate candidate modules on VPS.

23z_zz_genuine_kg_compat and24z_phonefarm_consistency are local staged and in VPS
inspect/build-candidates only; not active yet. Updated payload/module/real
metadata dryrun passes on isolated files, full image packing/fresh flash untested.
No new ROM ZIP. Detailed evidence:
outputs/debug-20261006/phonefarm-consistency/REPAIR-STATUS.md,
REMAINING-ISSUES.md, soak-consumers/review.json, panel-label/policy-audit.json.


## 2026-10-06 — current-device cleanup acceptance completed

Post-panel-label soak1241sec/21 samples: stable core PIDs, Enforcing all samples,
0 Java crashes and0 native fatal records. All targeted HMAC/RIL/IMS/SAT/Fabric/
orphan-job/cstate retry counters0. SDHMS alive with0 brightness EACCES. Temperature
30.6–32.9C; all partial wakelocks from startup released by sample3, no partial
locks in samples3–20. Normal app TEE level1 AES and prior owned AES/EC keys pass.
Owned probe keys removed.41 installed payload hashes match exactly. Temporary
soak/appcheck init files and helper removed. Final reboot completed1, Enforcing,
SystemUI/SDHMS/KM3 running, crash buffer empty, both disposable app packages gone.

23z_zz_genuine_kg_compat and24z_phonefarm_consistency now synced/active on local
kit and VPS kit/UN1CA. Real metadata/payload/guard dryrun passed. No fresh-flash
ROM ZIP gate. Kernel/proprietary sensorhub/ordinary app warning cleanup remains;
VK genuine PERMISSION_DENIED and SEM actual TA limitation preserved. This is
current-device core/targeted-consumer acceptance, not all-clean or certification.
Latest reports: phonefarm-consistency/runtime-acceptance.json, REPAIR-STATUS.md,
REMAINING-ISSUES.md, soak-post-label/review.json and final-reboot.txt.

## 2026-10-06 — fs-verity/cpuset/F2FS candidate staged

New 25z `trust_semantics` module is active in local and VPS source trees. It
keeps mandatory package idsig and signed-font verity behavior, while gating
only optional metadata hardening with the framework's real support predicate.
It creates the missing SurfaceFlinger child cpuset expected by the donor GPIS
profiles, and selects Samsung's F2FS node ioctl only for an actual F2FS `/data`.

Candidate SHA is `30abe33c535199d27b05f616ccdab8d0fcda771b1092b1ddb7ea06f427dd989a`.
Build/re-decode comparison shows only five intended classes changed; module
dry run passed. V2 was installed, booted Enforcing with SurfaceFlinger in
`cpuset:/sf`, and passed an 892-second/30-sample baseline with stable core PIDs,
real ext4 free-inode readings, no cpuset permission errors or Java/native fatal
records. V3 adds the two permission-module optional consumers and booted with
zero startup verity/classloader errors; role state matches its pre-trial XML.
V4 adds only two injector adapters, identical between baseline and active
permission APEX revisions. Preflight/installed boot and965-second/32-sample soak
pass with eight stable core PIDs, Enforcing, no fatal/verity/cpuset/F2FS errors,
temperature30.1–34.0C and17 real ext4 inode readings. V4 is active locally and
in both VPS kit/UN1CA trees. Optional metadata uses explicit unsupported
semantics; actual fs-verity protection and F2FS-mount testing are not claimed.
ADB intermittently stalls, and Play Integrity remains deferred. No new ZIP or
fresh-flash gate has been completed in this round. See
`outputs/debug-20261006/verity-cpuset-audit/AUDIT-STATUS.md`.
