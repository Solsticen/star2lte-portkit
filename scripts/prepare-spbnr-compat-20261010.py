"""Create a hash-locked SPBnR-only source candidate; never access a device.

The framework/JAR input is read only. This script emits one transformed class
for the caller's isolated combined assembly, and never edits a live build tree.
"""
from pathlib import Path
import argparse
import difflib
import hashlib
import json
import re

FRAMEWORK_SHA256 = '203c7fb4f0570d28fec6071a92f518e80a70f5f364737ce2db783f6a85fb4c36'
SOURCE_SHA256 = '94b0c59923ac7a44bbec8efbb6972de99d5be026bb504347815236e2fbd94354'
C = 'Lcom/samsung/android/lock/SPBnRManager;'
M = 'Lcom/samsung/android/lock/SPBnRManager$BnRMode;'
V = 'Lcom/android/internal/security/VerityUtils;'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def methods(text):
    return {m.group(1): m.group(0) for m in re.finditer(
        r'^\.method [^\n]*? ([^ \n]+)\n.*?^\.end method', text, re.M | re.S)}


def transform(text):
    original = methods(text)

    def edit(name, change):
        nonlocal text
        old = methods(text)[name]
        new = change(old)
        assert old != new, ('No edit', name)
        assert text.count(old) == 1
        text = text.replace(old, new, 1)

    # The existing Copy mode preserves BnR file management. None would disable
    # it and is deliberately not used for a missing fs-verity capability.
    helper = f'''.method private static blacklist selectEffectiveFsVerityMode()V
    .registers 2

    sget-object v0, {C}->mBnRMode:{M}
    sget-object v1, {M}->FsVerity:{M}
    if-ne v0, v1, :effective_mode_done

    invoke-static {{}}, {V}->isFsVeritySupported()Z
    move-result v0
    if-nez v0, :effective_mode_done

    sget-object v0, {M}->Copy:{M}
    sput-object v0, {C}->mBnRMode:{M}
    const-string v0, "SPBnRManager"
    const-string v1, "fs-verity unsupported: SPBnR Copy mode; backups are not fs-verity protected"
    invoke-static {{v0, v1}}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    :effective_mode_done
    return-void
.end method'''

    field = f'    sput-object v0, {C}->mBnRMode:{M}'
    edit('<clinit>()V', lambda old: old.replace(field,
         field + f'\n\n    invoke-static {{}}, {C}->selectEffectiveFsVerityMode()V', 1))
    edit('resetMode()V', lambda old: old.replace('    return-void',
         f'    invoke-static {{}}, {C}->selectEffectiveFsVerityMode()V\n\n    return-void'))

    # Original Copy mode accepted exists() alone. Preserve the existing
    # FsVerity nonempty/readFully check for copies too; no writes are added.
    bypass = f'''    sget-object v0, {C}->mBnRMode:{M}

    sget-object v2, {M}->Copy:{M}

    if-ne v0, v2, :cond_16

    goto :goto_54

'''
    assert original['checkValidState(Ljava/io/File;)Z'].count(bypass) == 1
    edit('checkValidState(Ljava/io/File;)Z', lambda old: old.replace(bypass, '', 1))

    # Return true only for real per-file protection. Unsupported or any
    # IOException returns false. The mandatory VerityUtils implementation and
    # its native failure propagation remain outside this patch.
    setup = f'''.method private static blacklist setUpFsVerity(Ljava/io/File;)Z
    .registers 5

    const-string v0, "SPBnRManager"
    sget-object v1, {C}->mBnRMode:{M}
    sget-object v2, {M}->FsVerity:{M}
    if-ne v1, v2, :protection_failed

    invoke-static {{}}, {V}->isFsVeritySupported()Z
    move-result v1
    if-eqz v1, :protection_failed

    invoke-static {{p0}}, {C}->hasFsverity(Ljava/io/File;)Z
    move-result v1
    if-nez v1, :protected

    const/high16 v1, 0x10000000
    :open_start
    invoke-static {{p0, v1}}, Landroid/os/ParcelFileDescriptor;->open(Ljava/io/File;I)Landroid/os/ParcelFileDescriptor;
    move-result-object v2
    :open_end
    .catch Ljava/io/IOException; {{:open_start .. :open_end}} :protection_io_failure

    :setup_start
    invoke-virtual {{v2}}, Landroid/os/ParcelFileDescriptor;->getFd()I
    move-result v3
    invoke-static {{v3}}, {V}->setUpFsverity(I)V

    invoke-static {{p0}}, {C}->hasFsverity(Ljava/io/File;)Z
    move-result v3
    if-nez v3, :setup_verified
    new-instance v1, Ljava/io/IOException;
    const-string v3, "fs-verity setup returned without verified file protection"
    invoke-direct {{v1, v3}}, Ljava/io/IOException;-><init>(Ljava/lang/String;)V
    throw v1

    :setup_verified
    new-instance v1, Ljava/lang/StringBuilder;
    const-string v3, "Verified fs-verity protection for "
    invoke-direct {{v1, v3}}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V
    invoke-virtual {{v1, p0}}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;
    invoke-virtual {{v1}}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v1
    invoke-static {{v0, v1}}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I
    :setup_end
    .catchall {{:setup_start .. :setup_end}} :setup_close_failure

    :close_start
    invoke-virtual {{v2}}, Landroid/os/ParcelFileDescriptor;->close()V
    :close_end
    .catch Ljava/io/IOException; {{:close_start .. :close_end}} :protection_io_failure
    goto :protected

    :setup_close_failure
    move-exception v1
    :cleanup_start
    invoke-virtual {{v2}}, Landroid/os/ParcelFileDescriptor;->close()V
    :cleanup_end
    .catchall {{:cleanup_start .. :cleanup_end}} :cleanup_suppressed
    goto :rethrow

    :cleanup_suppressed
    move-exception v2
    invoke-virtual {{v1, v2}}, Ljava/lang/Throwable;->addSuppressed(Ljava/lang/Throwable;)V
    :rethrow
    :rethrow_start
    throw v1
    :rethrow_end
    .catch Ljava/io/IOException; {{:rethrow_start .. :rethrow_end}} :protection_io_failure

    :protection_io_failure
    move-exception v1
    new-instance v2, Ljava/lang/StringBuilder;
    const-string v3, "Failed to verity-protect "
    invoke-direct {{v2, v3}}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V
    invoke-virtual {{v2, p0}}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;
    invoke-virtual {{v2}}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v2
    invoke-static {{v0, v2, v1}}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :protection_failed
    const/4 v1, 0x0
    return v1

    :protected
    const/4 v1, 0x1
    return v1
.end method'''
    edit('setUpFsVerity(Ljava/io/File;)V', lambda old: setup)

    protect_pair = f'''    invoke-static {{v6}}, {C}->setUpFsVerity(Ljava/io/File;)V

    invoke-static {{v7}}, {C}->setUpFsVerity(Ljava/io/File;)V'''
    protect_pair_new = f'''    invoke-static {{v6}}, {C}->setUpFsVerity(Ljava/io/File;)Z
    move-result v5

    invoke-static {{v7}}, {C}->setUpFsVerity(Ljava/io/File;)Z
    move-result v8

    if-eqz v5, :goto_ad
    if-eqz v8, :goto_ad'''

    for name, action in [('startBackuplist(Ljava/util/List;)Z', 'Backuped'),
                         ('startRestorelist(Ljava/util/List;)Z', 'Restored')]:
        old = methods(text)[name]
        assert old.count(protect_pair) == 1
        fmt = f'    const-string v0, "SPblobBNR, %d/%d files {action}!"'
        assert old.count(fmt) == 1
        fmt_new = f'''    sget-object v0, {C}->mBnRMode:{M}
    sget-object v1, {M}->FsVerity:{M}
    if-ne v0, v1, :copy_only_summary
    const-string v0, "SPblobBNR, %d/%d files {action} with verified fs-verity protection"
    goto :summary_format
    :copy_only_summary
    const-string v0, "SPblobBNR, %d/%d files {action} in Copy mode; fs-verity protection not enabled"
    :summary_format'''
        edit(name, lambda old, fmt=fmt, fmt_new=fmt_new:
             old.replace(protect_pair, protect_pair_new, 1).replace(fmt, fmt_new, 1))

    text += '\n\n' + helper + '\n'
    after = methods(text)
    changed = [n for n in original if original[n] != after.get(n)]
    assert set(changed) == {'<clinit>()V', 'resetMode()V',
                            'checkValidState(Ljava/io/File;)Z',
                            'setUpFsVerity(Ljava/io/File;)V',
                            'startBackuplist(Ljava/util/List;)Z',
                            'startRestorelist(Ljava/util/List;)Z'}
    assert set(after) - set(original) == {'selectEffectiveFsVerityMode()V',
                                        'setUpFsVerity(Ljava/io/File;)Z'}
    assert '->setUpFsVerity(Ljava/io/File;)V' not in text
    assert text.count('->setUpFsVerity(Ljava/io/File;)Z') == 4
    for n in original:
        if n not in changed:
            assert original[n] == after[n], n
    return text, changed


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, required=True)
    ap.add_argument('--framework', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    source_bytes = args.input.read_bytes()
    assert sha(source_bytes) == SOURCE_SHA256, 'Unexpected input SPBnR class'
    assert sha(args.framework.read_bytes()) == FRAMEWORK_SHA256, 'Unexpected input framework'
    assert not args.output.exists(), 'Output must be a new isolated directory'
    before = source_bytes.decode('utf-8').replace('\r\n', '\n')
    after, changed = transform(before)
    args.output.mkdir(parents=True)
    (args.output / 'SPBnRManager.before.smali').write_bytes(source_bytes)
    (args.output / 'SPBnRManager.after.smali').write_text(after, encoding='utf-8', newline='\n')
    (args.output / 'SPBnRManager.patch').write_text(''.join(difflib.unified_diff(
        before.splitlines(True), after.splitlines(True),
        fromfile='SPBnRManager.before.smali', tofile='SPBnRManager.after.smali')),
        encoding='utf-8', newline='\n')
    record = dict(status='OFFLINE_SOURCE_CANDIDATE_NOT_INSTALLED',
        input_framework_sha256=FRAMEWORK_SHA256, input_class_sha256=SOURCE_SHA256,
        output_class_sha256=sha(after.encode('utf-8')), changed_methods=changed,
        new_helper='selectEffectiveFsVerityMode()V',
        unsupported_behavior='Explicit existing Copy mode; managed backup/restore retained; no fs-verity success claim',
        supported_behavior='Protection count requires actual hasFsverity on source and destination; IOException fails',
        copy_validation='Existing nonempty readFully check also applies in Copy mode',
        unchanged_methods=sorted(set(methods(before)) - set(changed)),
        lower_level_verity_modified=False, phone_access=False,
        lock_data_read_or_written=False, input_build_modified=False,
        runtime_qualification='NOT_RUN')
    (args.output / 'source-lock.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    assert sha(args.input.read_bytes()) == SOURCE_SHA256
    assert sha(args.framework.read_bytes()) == FRAMEWORK_SHA256
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
