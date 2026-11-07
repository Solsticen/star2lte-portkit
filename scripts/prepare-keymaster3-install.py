from pathlib import Path
import hashlib
import json
import re

base = Path(__file__).resolve().parents[2]
out = base / 'outputs/debug-20261004'
manifest = json.loads((out / 'keymaster3-restore-manifest.json').read_text())
xml = (out / 'manifest-before-keymaster3.xml').read_bytes()
assert hashlib.sha256(xml).hexdigest() == '0b9eda4841e15fab4c52a19c23e50e443167ba1a4fa5c839239f71333d57a7a4'
text = xml.decode()
pattern = r'<hal[^>]*>\s*<name>android.hardware.keymaster</name>.*?</hal>'
blocks = re.findall(pattern, text, re.S)
assert len(blocks) == 1 and '<version>4.0</version>' in blocks[0]
block = blocks[0].replace('<version>4.0</version>', '<version>3.0</version>\n        <version>4.0</version>')
block = block.replace('<fqname>@4.0::IKeymasterDevice/default</fqname>', '<fqname>@3.0::IKeymasterDevice/default</fqname>\n        <fqname>@4.0::IKeymasterDevice/default</fqname>')
changed = text.replace(blocks[0], block).encode()
(out / 'manifest-with-keymaster3.xml').write_bytes(changed)
xmlhash = hashlib.sha256(changed).hexdigest()
pairs = '\n'.join('    ' + rel + ':' + entry['sha256'] + ' \\' for rel, entry in manifest['files'].items()).rstrip(' \\')
script = f'''#!/sbin/sh
set -eu
[ -x /sbin/twrp ]
[ "$(getprop ro.product.device)" = star2lte ]
mountpoint -q /vendor
[ "$(sha256sum /vendor/etc/vintf/manifest.xml | cut -d ' ' -f 1)" = 0b9eda4841e15fab4c52a19c23e50e443167ba1a4fa5c839239f71333d57a7a4 ]
[ "$(sha256sum /cache/manifest-with-keymaster3.xml | cut -d ' ' -f 1)" = {xmlhash} ]
SAVE=/cache/portkit-keymaster3-before
[ ! -e "$SAVE" ]
mkdir -m 700 "$SAVE"
cp -p /vendor/etc/vintf/manifest.xml "$SAVE/manifest.xml"
mkdir -p /cache/portkit-keymaster3-files
tar xf /cache/keymaster3-restore.tar -C /cache/portkit-keymaster3-files
for PAIR in \\
{pairs}; do
    REL=${{PAIR%:*}}
    HASH=${{PAIR##*:}}
    SOURCE=/cache/portkit-keymaster3-files/$REL
    DEST=/vendor/$REL
    [ "$(sha256sum "$SOURCE" | cut -d ' ' -f 1)" = "$HASH" ]
    if [ -e "$DEST" ]; then
        mkdir -p "$SAVE/$(dirname "$REL")"
        cp -p "$DEST" "$SAVE/$REL"
    else
        printf '%s\\n' "$REL" >> "$SAVE/added-files.txt"
    fi
    mkdir -p "$(dirname "$DEST")"
    cp "$SOURCE" "$DEST"
    chown 0:0 "$DEST"
    chmod 0644 "$DEST"
    case "$REL" in
        bin/*) chown 0:2000 "$DEST"; chmod 0755 "$DEST"; LABEL=hal_keymaster_default_exec ;;
        etc/*) LABEL=vendor_configs_file ;;
        *) LABEL=vendor_file ;;
    esac
    chcon -v u:object_r:$LABEL:s0 "$DEST"
    [ "$(sha256sum "$DEST" | cut -d ' ' -f 1)" = "$HASH" ]
done
chmod 0755 /vendor/lib64/keymaster3
chown 0:0 /vendor/lib64/keymaster3
chcon -v u:object_r:vendor_file:s0 /vendor/lib64/keymaster3
cp /cache/manifest-with-keymaster3.xml /vendor/etc/vintf/manifest.xml
chown 0:0 /vendor/etc/vintf/manifest.xml
chmod 0644 /vendor/etc/vintf/manifest.xml
chcon -v u:object_r:vendor_configs_file:s0 /vendor/etc/vintf/manifest.xml
sha256sum /vendor/etc/vintf/manifest.xml
sync
'''
(base / 'port-kit/scripts/recovery-install-keymaster3.sh').write_bytes(script.encode())
print('Prepared', len(manifest['files']), 'files; manifest', xmlhash)
