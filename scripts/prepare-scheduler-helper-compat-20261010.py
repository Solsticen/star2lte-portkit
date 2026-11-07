#!/usr/bin/env python3
"""Prepare guarded F02/F04/F05 candidates without changing source/device trees.

Input must be the retained bt6.1 tree or an exact extracted subset. Output is a
separate candidate directory. Integration must consume manifest.json hashes.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path


EXPECTED = {
    'system/system/etc/init/hw/init.rc': '900129fef588e2b844293f20a87316a71e0a4f4f5265475597a1027b43184b3c',
    'system/system/etc/task_profiles.json': '6ddb7001e914c71755afe8bc0c964563d5735b63beec02eb450165c310df265f',
    'vendor/etc/init/vendor.samsung_slsi.hardware.iva@1.0-service.rc': '9e56af177432ac86339347da2ff88ee8e9b124d9baa0d8834a6a4259e72bf1c7',
    'system/system/etc/init/unica_exynos9810_lte_migrate.rc': '83b849ffcd706a3e50ce6609197954b8900432bcb276d35d0810133411cf8497',
    'system/system/etc/init/unica_exynos9810_post_setup_cleanup.rc': 'fd9d5f567a4196ae0137740b697bbbd82222d500624af877b302113869774949',
    'system/system/etc/init/unica_launcher_defaults.rc': '6a1a22a9e495f74b061858f7b587b0be34325a3800375a5fb12f90d68cb4778f',
    'system/system/etc/init/unica_exynos9810_setup_brightness.rc': '691fa8bff49983c82fcefed158d85e1727ba4e58db8ca03e431bbb30fa7f9c52',
    'system/system/bin/unica_exynos9810_lte_migrate.sh': '7cbb1039a7ca3da0a6b242f246b3bd9f1cf652eb10ba938085b75fecce56a062',
    'system/system/bin/unica_exynos9810_post_setup_cleanup.sh': '07568d1063b5b958ca160fa5147ae377de1bd8d8c8175efcf2976be538745ec8',
    'system/system/bin/unica_launcher_defaults.sh': 'f903cff9b1dcca826385193d7f5ab6ddabbe907c6a141d440f6b6d7dc85623e3',
    'system/system/etc/selinux/plat_sepolicy.cil': 'c3bed53c30b4a494321421049bfcc591da35458ad61c76667b2f5b7faab5ac71',
    'vendor/etc/init/hw/init.samsungexynos9810.rc': '88deb866246c25eef4926ee9b11b5344c5878cbe399bb0f67d6cefeb0e7be1a6',
    'system/system/etc/init/aconfigd.rc': 'aebb9d75e9ae5bf3571ddd0c09d8a7f934bbd8f9f12f0dab82b9521485291a09',
    'vendor/etc/fstab.samsungexynos9810': 'a737ecdb8fd8fc9c34085f7a25c6dcd30549ad006e6430068608862c5fcc15bf',
    'vendor/etc/fstab.exynos9810': '4516730408e6f04126d766e64b88675bd2fb325af3df12c9f04259c77fab24d7',
    'system/system/etc/selinux/plat_file_contexts': 'df2c81add304fa5ca0e0724ad42c0d7fd6fd443b6da7fdc085df5f03a7823c9c',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected exactly one anchor: {old!r}')
    return text.replace(old, new, 1)


def cpuset_group(name, cpus):
    path = '/dev/cpuset/' + name
    return '\n'.join([
        f'    mkdir {path} 0755 system system',
        f'    copy /dev/cpuset/mems {path}/mems',
        f'    {cpus} {path}/cpus' if cpus.startswith('copy ') else f'    write {path}/cpus {cpus}',
        f'    chown system system {path}/tasks',
        f'    chown system system {path}/cgroup.procs',
        f'    chown system system {path}/cpus',
        f'    chmod 0664 {path}/tasks',
        f'    chmod 0664 {path}/cgroup.procs',
        f'    chmod 0664 {path}/cpus',
    ]) + '\n'


LTE_SCRIPT = r'''#!/system/bin/sh
# A shell-owned boot migration uses the existing supported shell policy.
PATH=/system/bin
TAG=UN1CA-Exynos9810-RIL
STATE=/data/local/tmp/portkit-boot
STAMP=$STATE/exynos9810_lte_mask_v2
umask 077
[ -L "$STATE" ] && exit 1
[ -L "$STAMP" ] && exit 1
[ -f "$STAMP" ] && exit 0
mkdir -p "$STATE" || exit 1

OLD_NAMES='GPRS|EDGE|UMTS|HSDPA|HSUPA|HSPA|HSPA+|GSM'
NEW_NAMES='GPRS|EDGE|UMTS|HSDPA|HSUPA|HSPA|LTE|HSPA+|GSM|LTE_CA'
LTE_BINARY=01001101001110000111

# Only the exact inherited legacy default may be changed. Never infer readiness
# from an error string, and never stamp a failed setter merely because rc=0.
ATTEMPT=0
while [ "$ATTEMPT" -lt 30 ]; do
    FOUND_SUB=0
    RETRY=0
    CHANGED=0
    for SLOT in 0 1; do
        CURRENT="$(cmd phone get-allowed-network-types-for-users -s "$SLOT" 2>&1)"
        RESULT=$?
        case "$CURRENT" in
            *'No valid subscription'*) continue ;;
        esac
        [ "$RESULT" -eq 0 ] || { RETRY=1; continue; }
        case "$CURRENT" in
            ''|*Exception*|*Error*|*failed*|*UNKNOWN*|*'not found'*) RETRY=1; continue ;;
        esac
        # Successful unknown-format output is left unchanged and retried.
        case "$CURRENT" in
            "$OLD_NAMES"|50055|00001100001110000111)
                FOUND_SUB=1
                SET_RESULT="$(cmd phone set-allowed-network-types-for-users -s "$SLOT" "$LTE_BINARY" 2>&1)"
                SET_RC=$?
                if [ "$SET_RC" -ne 0 ] || [ "$SET_RESULT" != 'set-allowed-network-types-for-users completed' ]; then
                    RETRY=1
                    continue
                fi
                VERIFIED="$(cmd phone get-allowed-network-types-for-users -s "$SLOT" 2>&1)"
                VERIFY_RC=$?
                case "$VERIFIED" in
                    "$NEW_NAMES"|316295|01001101001110000111)
                        [ "$VERIFY_RC" -eq 0 ] || { RETRY=1; continue; }
                        CHANGED=1
                        log -t "$TAG" "Migrated exact inherited legacy network mask on slot $SLOT"
                        ;;
                    *) RETRY=1 ;;
                esac
                ;;
            *[!0-9]*)
                # Accept only the platform's known canonical network names.
                if printf '%s\n' "$CURRENT" | grep -Eq '^(GPRS|EDGE|UMTS|CDMA|EVDO_0|EVDO_A|1xRTT|HSDPA|HSUPA|HSPA|IDEN|EVDO_B|LTE|EHRPD|HSPA\+|GSM|TD_SCDMA|IWLAN|LTE_CA|NR)(\|(GPRS|EDGE|UMTS|CDMA|EVDO_0|EVDO_A|1xRTT|HSDPA|HSUPA|HSPA|IDEN|EVDO_B|LTE|EHRPD|HSPA\+|GSM|TD_SCDMA|IWLAN|LTE_CA|NR))*$'; then
                    FOUND_SUB=1
                else
                    RETRY=1
                fi
                ;;
            *) FOUND_SUB=1 ;;
        esac
    done
    if [ "$FOUND_SUB" -eq 1 ] && [ "$RETRY" -eq 0 ]; then
        printf 'verified\n' > "$STAMP" || exit 1
        log -t "$TAG" "Network mask migration verified (changed=$CHANGED)"
        exit 0
    fi
    ATTEMPT=$((ATTEMPT + 1))
    [ "$ATTEMPT" -lt 30 ] && sleep 2
done
log -p w -t "$TAG" 'Subscription not ready or migration unverified; retry next boot'
exit 1
'''

CLEANUP_SCRIPT = r'''#!/system/bin/sh
PATH=/system/bin
TAG=UN1CA-Exynos9810-Setup
# No private app files or persistent stamps are needed for this operation.
COUNT=0
while [ "$COUNT" -lt 90 ]; do
    COMPLETE="$(settings --user 0 get secure user_setup_complete 2>/dev/null)"
    COMPLETE_RC=$?
    PROVISIONED="$(settings get global device_provisioned 2>/dev/null)"
    PROVISIONED_RC=$?
    if [ "$COMPLETE_RC" -eq 0 ] && [ "$PROVISIONED_RC" -eq 0 ] && \
            [ "$COMPLETE" = '1' ] && [ "$PROVISIONED" = '1' ]; then
        if am force-stop --user 0 com.google.android.setupwizard; then
            log -t "$TAG" 'Stopped completed Google SetupWizard for user 0'
            exit 0
        fi
        log -p e -t "$TAG" 'Failed to stop completed Google SetupWizard'
        exit 1
    fi
    COUNT=$((COUNT + 1))
    [ "$COUNT" -lt 90 ] && sleep 1
done
log -p i -t "$TAG" 'Setup incomplete; preserve SetupWizard and retry next boot'
exit 0
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    src = args.tree.resolve()
    dst = args.output.resolve()
    if src == dst or src in dst.parents or dst in src.parents:
        raise SystemExit('Source and output must be separate non-nested trees')
    data = {}
    for name, expected in EXPECTED.items():
        raw = (src / name).read_bytes()
        if digest(raw) != expected:
            raise SystemExit(f'Hash mismatch: {name}: {digest(raw)} != {expected}')
        data[name] = raw.decode('utf-8')
    policy = data['system/system/etc/selinux/plat_sepolicy.cil']
    for rule in [
        '(allow init shell (process (transition)))',
        '(allow shell shell_exec (file (read getattr map execute open entrypoint)))',
        '(allow shell system_file (file (getattr map execute execute_no_trans)))',
        '(allow shell shell_data_file (file (ioctl read write create getattr setattr lock append map unlink rename open watch watch_reads)))',
        '(allow init base_typeattr_756 (dir (ioctl read create getattr setattr open search)))',
        '(allow init base_typeattr_757 (dir (write relabelfrom add_name remove_name rmdir)))',
        '(typeattributeset base_typeattr_756 (and (file_type ) (not (bpffs_type exec_type system_file_type system_dlkm_file_type vendor_file_type nativetest_data_file app_data_file privapp_data_file system_app_data_file misc_logd_file vm_data_file ))))',
        '(typeattributeset base_typeattr_757 (and (file_type ) (not (bpffs_type exec_type system_file_type system_dlkm_file_type vendor_file_type system_userdir_file vendor_userdir_file shell_data_file nativetest_data_file credstore_data_file keystore_data_file media_userdir_file vold_data_file app_data_file privapp_data_file system_app_data_file misc_logd_file vm_data_file ))))',
    ]:
        if rule not in policy:
            raise SystemExit('Missing required existing policy rule: ' + rule)
    contexts = data['system/system/etc/selinux/plat_file_contexts']
    assert '/metadata/aconfig(/.*)?    u:object_r:aconfig_storage_metadata_file:s0' in contexts
    assert '/metadata/aconfig/flags(/.*)?    u:object_r:aconfig_storage_flags_metadata_file:s0' in contexts
    for fstab_name in ('vendor/etc/fstab.samsungexynos9810', 'vendor/etc/fstab.exynos9810'):
        cache = next(line for line in data[fstab_name].splitlines() if not line.startswith('#') and len(line.split()) > 1 and line.split()[1] == '/cache')
        assert cache.split()[2] == 'ext4' and 'latemount' not in cache

    init_name = 'system/system/etc/init/hw/init.rc'
    init = data[init_name]
    # Only base mkdir/ownership/permission commands move. Donor ssg controls
    # stay in early-fs; no IO scheduler, controller map or GPIS hint changes.
    lines = init.splitlines(keepends=True)
    moved = []
    for line in lines:
        if line.startswith(('    mkdir ', '    chown ', '    chmod ')) and '/dev/blkio/' in line:
            path = line.split()[-1] if not line.startswith('    mkdir ') else line.split()[1]
            if path in {f'/dev/blkio/{n}{suffix}' for n in ('top', 'high', 'normal', 'low') for suffix in ('', '/tasks', '/cgroup.procs')}:
                moved.append(line)
    if len(moved) != 24:
        raise SystemExit(f'Unexpected blkio initialization count: {len(moved)}')
    for line in moved:
        init = once(init, line, '')
    early = '\n    # PortKit: cgroup mount precedes early-init; children precede all exec/start consumers.\n'
    early += ''.join(moved)
    early += '\n    # Full parent mask for high capacity system services; little CPUs for moderate.\n'
    early += cpuset_group('foreground-boost', 'copy /dev/cpuset/cpus')
    early += cpuset_group('moderate', '0-3')
    init = once(init, 'on early-init\n', 'on early-init\n' + early + '\n')
    # Keep the later SDHMS permission block but initialize its missing mask too.
    init = once(init, '    mkdir /dev/cpuset/moderate\n    copy /dev/cpuset/mems /dev/cpuset/moderate/mems\n',
                '    mkdir /dev/cpuset/moderate\n    write /dev/cpuset/moderate/cpus 0-3\n    copy /dev/cpuset/mems /dev/cpuset/moderate/mems\n')

    # The original vendor action could not create cache storage: mkdir and
    # restorecon run in vendor_init. Platform init already has these rights.
    # Preserve the port's existing persistent CACHE backing, before aconfigd
    # post-fs initialization. No new filesystem or SELinux rule is introduced.
    vendor_hw_name = 'vendor/etc/init/hw/init.samsungexynos9810.rc'
    metadata_block = '    # UN1CA Exynos9810 metadata bind mount for devices without a metadata partition.\n    mkdir /cache/metadata 0771 root system\n    mount none /cache/metadata /metadata bind\n    restorecon_recursive /metadata\n\n'
    vendor_hw = once(data[vendor_hw_name], metadata_block, '')
    init = once(init, 'on post-fs\n', 'on post-fs\n    # PortKit: platform init owns the existing persistent CACHE metadata binding.\n    # CACHE was mounted during fs; this precedes aconfigd.rc post-fs actions.\n    mkdir /cache/metadata 0771 root system\n    mount none /cache/metadata /metadata bind\n    restorecon_recursive /metadata\n\n')

    iva_name = 'vendor/etc/init/vendor.samsung_slsi.hardware.iva@1.0-service.rc'
    iva = once(data[iva_name], '    # TODO: add SCore cpuset to android/vendor/samsung/system/bootcpuset/init.bootcpuset.rc?\n    writepid /dev/cpuset/cameraserver/tasks /dev/stune/top-app/tasks\n',
               '    # CameraServiceCapacity joins the actual camera-daemon group.\n    task_profiles CameraServiceCapacity\n    writepid /dev/stune/top-app/tasks\n')

    lte_rc = '''# 9810 devices have no eUICC; clear donor mode before Samsung RIL starts.
on post-fs-data
    setprop persist.ril.esim.slotswitch ""

on property:sys.boot_completed=1
    start unica_exynos9810_lte_migrate

service unica_exynos9810_lte_migrate /system/bin/sh /system/bin/unica_exynos9810_lte_migrate.sh
    class late_start
    user shell
    group shell
    disabled
    oneshot
    timeout_period 90
    seclabel u:r:shell:s0
'''
    cleanup_rc = '''on property:sys.boot_completed=1
    start unica_exynos9810_post_setup_cleanup

service unica_exynos9810_post_setup_cleanup /system/bin/sh /system/bin/unica_exynos9810_post_setup_cleanup.sh
    class late_start
    user shell
    group shell
    disabled
    oneshot
    timeout_period 120
    seclabel u:r:shell:s0
'''
    changes = {
        init_name: init,
        vendor_hw_name: vendor_hw,
        iva_name: iva,
        'system/system/etc/init/unica_exynos9810_lte_migrate.rc': lte_rc,
        'system/system/bin/unica_exynos9810_lte_migrate.sh': LTE_SCRIPT,
        'system/system/etc/init/unica_exynos9810_post_setup_cleanup.rc': cleanup_rc,
        'system/system/bin/unica_exynos9810_post_setup_cleanup.sh': CLEANUP_SCRIPT,
        'system/system/etc/init/unica_launcher_defaults.rc': '# Deprecated: boot-time mutation of launcher private DataStore is not required.\n# The launcher retains ownership of its preferences and current Home settings.\n# No service or trigger is registered; no write permission is added.\n',
        'system/system/etc/init/unica_exynos9810_setup_brightness.rc': '# Brightness helper boot trigger retired at user request (repair declined).\n# Current framework brightness behavior is retained.\n# No service or trigger is registered.\n',
    }
    profiles = json.loads(data['system/system/etc/task_profiles.json'])
    camera = next(p for p in profiles['Profiles'] if p['Name'] == 'CameraServiceCapacity')
    assert camera['Actions'] == [{'Name': 'JoinCgroup', 'Params': {'Controller': 'cpuset', 'Path': 'camera-daemon'}}]
    for command in ('mkdir /dev/blkio/normal', 'mkdir /dev/cpuset/foreground-boost', 'mkdir /dev/cpuset/moderate'):
        assert init.index(command) < init.index('    start ueventd')
    assert 'write /dev/cpuset/moderate/cpus 0-3' in init
    assert '/dev/cpuset/cameraserver' not in iva
    assert 'mount none /cache/metadata /metadata bind' not in vendor_hw
    assert init.index('mount none /cache/metadata /metadata bind') < init.index('    start iod')
    assert all('u:r:su:s0' not in v for n, v in changes.items() if n.endswith('.rc') and n != init_name)
    dst.mkdir(parents=True, exist_ok=True)
    manifest = {'schema': 1, 'source_inputs': EXPECTED, 'changes': [], 'qualification': 'static candidate; no device operations'}
    diff = []
    for name, new in changes.items():
        raw = new.encode('utf-8')
        out = dst / 'payload' / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw)
        manifest['changes'].append({'path': name, 'before_sha256': EXPECTED[name], 'after_sha256': digest(raw), 'mode': '0755' if name.endswith('.sh') else '0644', 'context': 'u:object_r:system_file:s0' if name.startswith('system/') else 'retain-existing'})
        diff.extend(difflib.unified_diff(data[name].splitlines(True), new.splitlines(True), fromfile='a/' + name, tofile='b/' + name))
    (dst / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (dst / 'candidate.diff').write_text(''.join(diff), encoding='utf-8')
    print(json.dumps({'output': str(dst), 'changed_files': len(changes), 'static_assertions': 'PASS', 'unchanged_profiles_sha256': EXPECTED['system/system/etc/task_profiles.json']}, indent=2))


if __name__ == '__main__':
    main()
