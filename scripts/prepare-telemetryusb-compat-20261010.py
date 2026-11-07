"""Emit isolated F06 code candidates; no device, BPF/network or live build edits."""
from pathlib import Path
import difflib
import hashlib
import json
import re
import shutil
import subprocess

K = Path('/home/mkla1111/s9-port-build/port-kit')
A = K / 'inspect/rom-fix-20261010/telemetry-usb'
O = A / 'candidate'
J = K / 'workspace/un1ca/out/tools/bin/apktool.jar'
U = 'Lcom/android/internal/os/KernelCpuUidTimeReader$KernelCpuUidUserSysTimeReader;'
BT = 'Lcom/android/server/power/stats/BluetoothPowerStatsCollector;'
files = [
    ('framework', 'com/android/internal/os/KernelCpuUidTimeReader$KernelCpuUidUserSysTimeReader.smali',
     '50247ed6c69b6c702c6c95b01260a0dc24f4b5b3e563d6e2513e333c96e29a50'),
    ('services', 'com/android/server/power/stats/BluetoothPowerStatsCollector.smali',
     '0f13254421edb76035f940b55f20ffcbdbfe74e47100a777b32027dcb37359d0')]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def methods(text):
    return {m.group(1): m.group(0) for m in re.finditer(
        r'^\.method [^\n]*? ([^ \n]+)\n.*?^\.end method', text, re.M | re.S)}


def canonical(text):
    lines = [s.strip() for s in text.splitlines() if s.strip() and not s.strip().startswith('#')]
    labels, count = {}, 0
    for s in lines:
        if s.startswith(':'):
            labels[s] = ':instruction_' + str(count)
        elif not s.startswith('.'):
            count += 1
    return '\n'.join(re.sub(r':\w+', lambda m: labels.get(m.group(0), m.group(0)), s)
                     for s in lines if not s.startswith(':'))


def run(cmd, log):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    log.write_text(p.stdout + p.stderr)
    assert p.returncode == 0, p.stderr


def patch_uid(old):
    header = '# direct methods'
    assert old.count(header) == 1
    after = old.replace(header, f'.field private blacklist mKernelUidRemovalUnavailableLogged:Z\n\n\n' + header, 1)
    name = 'removeUidsFromKernelModule(II)V'
    body = methods(after)[name]
    anchor = '    .registers 8\n'
    assert body.count(anchor) == 1
    guard = f'''
    invoke-direct {{p0}}, {U}->hasLegacyUidRemovalEndpoint()Z
    move-result v0
    if-nez v0, :legacy_uid_removal_present
    return-void

    :legacy_uid_removal_present
'''
    after = after.replace(body, body.replace(anchor, anchor + guard, 1), 1)
    helper = f'''
.method private blacklist hasLegacyUidRemovalEndpoint()Z
    .registers 4

    const-string v0, "/proc/uid_cputime/remove_uid_range"
    :stat_start
    invoke-static {{v0}}, Landroid/system/Os;->stat(Ljava/lang/String;)Landroid/system/StructStat;
    :stat_end
    .catch Landroid/system/ErrnoException; {{:stat_start .. :stat_end}} :stat_failure
    goto :endpoint_present_or_other_error

    :stat_failure
    move-exception v0
    iget v1, v0, Landroid/system/ErrnoException;->errno:I
    sget v2, Landroid/system/OsConstants;->ENOENT:I
    if-ne v1, v2, :endpoint_present_or_other_error

    iget-boolean v0, p0, {U}->mKernelUidRemovalUnavailableLogged:Z
    if-nez v0, :endpoint_absent
    const/4 v0, 0x1
    iput-boolean v0, p0, {U}->mKernelUidRemovalUnavailableLogged:Z
    iget-object v0, p0, {U}->mTag:Ljava/lang/String;
    const-string v1, "legacy UID CPU kernel cleanup unsupported: endpoint absent; userspace UID cleanup retained"
    invoke-static {{v0, v1}}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    :endpoint_absent
    const/4 v0, 0x0
    return v0

    :endpoint_present_or_other_error
    const/4 v0, 0x1
    return v0
.end method
'''
    return after + helper, [name], ['hasLegacyUidRemovalEndpoint()Z']


def patch_bt(old):
    name = 'collectStats()Lcom/android/internal/os/PowerStats;'
    body = methods(old)[name]
    anchor = '''    :cond_c2
    invoke-virtual {v5, v6, v7}, Landroid/bluetooth/BluetoothAdapter;->requestControllerActivityEnergyInfo(Ljava/util/concurrent/Executor;Landroid/bluetooth/BluetoothAdapter$OnBluetoothActivityEnergyInfoCallback;)V'''
    assert body.count(anchor) == 1
    guarded = '''    :cond_c2
    invoke-virtual {v5}, Landroid/bluetooth/BluetoothAdapter;->isEnabled()Z
    move-result v8
    if-eqz v8, :goto_bf

    invoke-virtual {v5, v6, v7}, Landroid/bluetooth/BluetoothAdapter;->requestControllerActivityEnergyInfo(Ljava/util/concurrent/Executor;Landroid/bluetooth/BluetoothAdapter$OnBluetoothActivityEnergyInfoCallback;)V'''
    body_new = body.replace(anchor, guarded, 1)
    duration_anchor = f'''    iget-object v0, p0, {BT}->mPowerStats:Lcom/android/internal/os/PowerStats;

    iget-object v0, v0, Lcom/android/internal/os/PowerStats;->uidStats:Landroid/util/SparseArray;'''
    assert body_new.count(duration_anchor) == 1
    duration_reset = f'''    iget-object v0, p0, {BT}->mPowerStats:Lcom/android/internal/os/PowerStats;

    iput-wide v3, v0, Lcom/android/internal/os/PowerStats;->durationMs:J

    iget-object v0, v0, Lcom/android/internal/os/PowerStats;->uidStats:Landroid/util/SparseArray;'''
    body_new = body_new.replace(duration_anchor, duration_reset, 1)
    return old.replace(body, body_new, 1), [name], []


assert not O.exists()
O.mkdir()
records = []
for (kind, rel, expected), transform in zip(files, [patch_uid, patch_bt]):
    source = A / kind / rel
    assert sha(source) == expected
    old = source.read_text()
    new, changed, added = transform(old)
    before_methods, after_methods = methods(old), methods(new)
    assert set(after_methods) - set(before_methods) == set(added)
    assert [n for n in before_methods if before_methods[n] != after_methods[n]] == changed
    target = O / kind / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(new)
    (O / (kind + '.patch')).write_text(''.join(difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), fromfile=rel, tofile=rel)))
    # Check the entire original DEX source tree and assemble a new DEX. All
    # original non-owned classes remain byte-identical as source inputs.
    isolated = O / (kind + '-assembly')
    shutil.copytree(A / kind, isolated)
    source_hashes = {str(p.relative_to(A / kind)): sha(p) for p in (A / kind).rglob('*.smali')}
    shutil.copyfile(target, isolated / rel)
    candidate_hashes = {str(p.relative_to(isolated)): sha(p) for p in isolated.rglob('*.smali')}
    assert set(source_hashes) == set(candidate_hashes)
    assert [p for p in source_hashes if source_hashes[p] != candidate_hashes[p]] == [rel]
    dex = O / (kind + '-candidate.dex')
    run(['java', '-cp', str(J), 'com.android.tools.smali.smali.Main', 'assemble',
         str(isolated), '-o', str(dex), '-a', '29'], O / (kind + '-assemble.log'))
    assert dex.read_bytes()[:8] == b'dex\n039\x00'
    klass = U if kind == 'framework' else BT
    rt = O / (kind + '-roundtrip')
    run(['java', '-cp', str(J), 'com.android.tools.smali.baksmali.Main', 'disassemble',
         str(dex), '-o', str(rt), '--classes', klass], O / (kind + '-roundtrip.log'))
    rt_methods = methods((rt / rel).read_text())
    assert set(rt_methods) == set(after_methods)
    for name in after_methods:
        assert canonical(after_methods[name]) == canonical(rt_methods[name]), name
    # Public removal clears the superclass data before invoking the guarded
    # kernel-only operation, and is byte-identical in the candidate.
    if kind == 'framework':
        for name in ['removeUid(I)V', 'removeUidsInRange(II)V']:
            b = after_methods[name]
            assert b.index('invoke-super') < b.index('->removeUidsFromKernelModule')
        helper = after_methods[added[0]]
        assert 'OsConstants;->ENOENT:I' in helper and 'if-ne v1, v2, :endpoint_present_or_other_error' in helper
    else:
        tail = ':goto_1cc\n'
        assert body_new if False else True
        assert before_methods[changed[0]][before_methods[changed[0]].index(tail):] == after_methods[changed[0]][after_methods[changed[0]].index(tail):]
        assert '->requestControllerActivityEnergyInfo(' in after_methods[changed[0]]
        assert 'Cannot acquire BluetoothActivityEnergyInfo' in after_methods[changed[0]]
    records.append(dict(kind=kind, input_class_sha256=expected, output_class_sha256=sha(target),
                        changed_methods=changed, added_methods=added,
                        changed_source_classes=[rel], decoded_class_count=len(source_hashes),
                        dex_sha256=sha(dex), dex_version='039', roundtrip_all_methods_match=True))
    assert sha(source) == expected
record = dict(status='OFFLINE_F06_SOURCE_CANDIDATES_ASSEMBLY_ROUNDTRIP_PASS', classes=records,
    uid_cleanup='Only known ENOENT skips missing kernel backend; userspace removal retained; other stat/write failures remain visible',
    bluetooth='OFF uses original null activity-info path; scan/real energy preserved; per-sample controller duration reset to prevent stale reuse',
    bpf_native_networking_modified=False, usb_config_modified=False,
    original_build_modified=False, phone_access=False, runtime_qualification='NOT_RUN')
(O / 'validation.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
