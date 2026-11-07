"""Prepare a hash-guarded F-only runtime patch; no phone operations here."""
from pathlib import Path
import hashlib,json,shutil,zipfile
K=Path('/home/mkla1111/s9-port-build/port-kit');R=K/'workspace/custom-s947b-u7d-20261007';B=K/'workspace/universal-fn'
D=R/'diagnostic-f';assert not D.exists();D.mkdir()
changes=json.loads((R/'identity-patches.json').read_text())
for i,item in enumerate(changes):
    shutil.copy2(R/'tree'/item['partition']/item['path'],D/f'new-{i}')
    shutil.copy2(B/'tree'/item['partition']/item['path'],D/f'old-{i}')
shutil.copy2(R/'payload/boot-SM-G965F.img',D/'new-boot.img')
shutil.copy2(B/'payload/boot-SM-G965F.img',D/'old-boot.img')
script=['#!/sbin/sh','set -eu','[ "$(getprop ro.boot.em.model)" = SM-G965F ]',
        '[ "$(id -u)" = 0 ]','P=/tmp/portkit-s947b-f-diagnostic',
        'S=/system_root','B=/dev/block/platform/11120000.ufs/by-name/BOOT',
        '[ "$(readlink -f "$B")" = /dev/block/sda10 ]',
        'mountpoint -q "$S" || mount -t ext4 /dev/block/platform/11120000.ufs/by-name/SYSTEM "$S"',
        'sha() { sha256sum "$1" | cut -d " " -f1; }',
        '[ "$(head -c 38973456 "$B" | sha256sum | cut -d " " -f1)" = a48e442a33063051adb3cd84b1eeff89b68f65f96415033b2a6b01ef8494b633 ]']
for i,x in enumerate(changes):
    script.extend([f'[ "$(sha "$S/{x["path"]}")" = {x["before"]} ]',f'[ "$(sha "$P/new-{i}")" = {x["after"]} ]'])
script += ['[ "$(sha "$P/new-boot.img")" = 0771bee0cd49197b6f6763165a7f9e79608157393cee7dd926167ffdb2ec000f ]',
           'mount -o remount,rw "$S"']
for i,x in enumerate(changes):
    script += [f'cat "$P/new-{i}" >"$S/{x["path"]}"',f'[ "$(sha "$S/{x["path"]}")" = {x["after"]} ]']
script += ['dd if="$P/new-boot.img" of="$B" bs=4096','sync',
           '[ "$(head -c 38973456 "$B" | sha256sum | cut -d " " -f1)" = 0771bee0cd49197b6f6763165a7f9e79608157393cee7dd926167ffdb2ec000f ]',
           'mount -o remount,ro "$S"','echo F_CUSTOM_FILES_AND_BOOT_HASH_PASS']
(D/'apply.sh').write_text('\n'.join(script)+'\n')
rollback=['#!/sbin/sh','set -eu','[ "$(getprop ro.boot.em.model)" = SM-G965F ]','P=/tmp/portkit-s947b-f-diagnostic','S=/system_root',
          'mountpoint -q "$S" || mount -t ext4 /dev/block/platform/11120000.ufs/by-name/SYSTEM "$S"',
          'mount -o remount,rw "$S"','sha() { sha256sum "$1" | cut -d " " -f1; }']
for i,x in enumerate(changes):
    rollback += [f'[ "$(sha "$P/old-{i}")" = {x["before"]} ]', f'cat "$P/old-{i}" >"$S/{x["path"]}"']
rollback += ['[ "$(sha "$P/old-boot.img")" = a48e442a33063051adb3cd84b1eeff89b68f65f96415033b2a6b01ef8494b633 ]',
             'dd if="$P/old-boot.img" of=/dev/block/platform/11120000.ufs/by-name/BOOT bs=4096','sync','mount -o remount,ro "$S"','echo BASELINE_F_RESTORED']
(D/'rollback.sh').write_text('\n'.join(rollback)+'\n')
with zipfile.ZipFile(R/'out/F-diagnostic-custom-preserve-data.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for p in D.iterdir():z.write(p,p.name)
print(json.dumps({'diagnostic':'4 identity files + F BOOT; no userdata/cache/GPT writes','archive':str(R/'out/F-diagnostic-custom-preserve-data.zip')},indent=2))
