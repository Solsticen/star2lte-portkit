"""Stage an additive legacy KG SDK; preserve existing 42 Binder transactions.

Offline candidate only. It cannot be flashed until a genuine compatible
service implements the added calls and every required gate passes.
"""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import zipfile

kit = Path('/home/mkla1111/s9-port-build/port-kit')
tool = kit / 'workspace/un1ca/out/tools/bin/apktool'
source = kit / 'workspace/un1ca/out/target/star2lte/work_dir/system/system/framework/framework.jar'
assert hashlib.sha256(source.read_bytes()).hexdigest() == 'b697cde03be46231e81f551322b14922dcd40fe8d5c7edbe0fdd4bd10884f894'
base = kit / 'inspect/framework-before-legacy-kg'
if not (base / 'apktool.yml').exists():
    subprocess.run([str(tool), 'd', '-r', '-j', '4', str(source), '-o', str(base)], check=True)
target = kit / 'inspect/framework-legacy-kg-candidate'
assert not target.exists()
shutil.copytree(base, target)
old = kit / 'inspect/g965-framework-original'
def only(root, name):
    files = list(root.rglob(name))
    assert len(files) == 1, (name, len(files))
    return files[0]
def methods(text):
    return {b.splitlines()[0].split()[-1]: b for b in re.findall(r'^\.method[^\n]*\n.*?^\.end method', text, re.M | re.S)}
def replace_method(text, sig, replacement):
    pattern = r'^\.method[^\n]* ' + re.escape(sig) + r'\n.*?^\.end method'
    output, n = re.subn(pattern, lambda _: replacement, text, flags=re.M | re.S)
    assert n == 1, sig
    return output
interface = only(target, 'IKnoxGuardManager.smali')
original_methods = methods(interface.read_text())
old_methods = methods(only(old, 'IKnoxGuardManager.smali').read_text())
extra = sorted(set(old_methods) - set(original_methods))
assert len(extra) == 13
stub = only(target, 'IKnoxGuardManager$Stub.smali')
stub_before = stub.read_text()
transactions = dict((n, int(v, 16)) for n, v in re.findall(r'TRANSACTION_(\w+):I = (0x[0-9a-f]+)', stub_before))
assert sorted(transactions.values()) == list(range(1, 43))
ids = {sig: 43 + i for i, sig in enumerate(extra)}
interface.write_text(interface.read_text() + '\n\n' + '\n\n'.join(old_methods[s] for s in extra) + '\n')

def types(sig):
    params = re.search(r'\((.*?)\)', sig)[1]
    items = re.findall(r'L[^;]+;|\[[ZBIJSFDCL]|[ZBIJSFDC]', params)
    assert ''.join(items) == params, sig
    return items, sig.split(')', 1)[1]
def parcel_write(arg, register):
    if arg == 'Z':
        return f'    invoke-virtual {{v0, {register}}}, Landroid/os/Parcel;->writeBoolean(Z)V\n'
    if arg == 'Ljava/lang/String;':
        return f'    invoke-virtual {{v0, {register}}}, Landroid/os/Parcel;->writeString(Ljava/lang/String;)V\n'
    if arg == 'Ljava/util/List;':
        return f'    invoke-virtual {{v0, {register}}}, Landroid/os/Parcel;->writeStringList(Ljava/util/List;)V\n'
    assert arg in ['Landroid/content/ComponentName;', 'Landroid/os/UserHandle;'], arg
    return f'    const/4 v4, 0x0\n    invoke-virtual {{v0, {register}, v4}}, Landroid/os/Parcel;->writeTypedObject(Landroid/os/Parcelable;I)V\n'
def proxy_method(sig, tx):
    params, result = types(sig)
    assert result in ['V', 'Z'] and len(params) <= 3
    body = f'''.method public blacklist {sig}
    .locals 6
    .annotation system Ldalvik/annotation/Throws;
        value = {{ Landroid/os/RemoteException; }}
    .end annotation
    iget-object v2, p0, Lcom/samsung/android/knoxguard/IKnoxGuardManager$Stub$Proxy;->mRemote:Landroid/os/IBinder;
    invoke-static {{v2}}, Landroid/os/Parcel;->obtain(Landroid/os/IBinder;)Landroid/os/Parcel;
    move-result-object v0
    invoke-static {{}}, Landroid/os/Parcel;->obtain()Landroid/os/Parcel;
    move-result-object v1
    :try_start_portkit
    const-string v3, "com.samsung.android.knoxguard.IKnoxGuardManager"
    invoke-virtual {{v0, v3}}, Landroid/os/Parcel;->writeInterfaceToken(Ljava/lang/String;)V
'''
    for i, arg in enumerate(params, 1):
        body += parcel_write(arg, f'p{i}')
    body += f'''    const/16 v3, {hex(tx)}
    const/4 v4, 0x0
    invoke-interface {{v2, v3, v0, v1, v4}}, Landroid/os/IBinder;->transact(ILandroid/os/Parcel;Landroid/os/Parcel;I)Z
    move-result v5
    if-nez v5, :transacted_portkit
    new-instance v5, Landroid/os/RemoteException;
    const-string v3, "Legacy Knox Guard transaction is unsupported"
    invoke-direct {{v5, v3}}, Landroid/os/RemoteException;-><init>(Ljava/lang/String;)V
    throw v5
    :transacted_portkit
    invoke-virtual {{v1}}, Landroid/os/Parcel;->readException()V
'''
    if result == 'Z':
        body += '    invoke-virtual {v1}, Landroid/os/Parcel;->readBoolean()Z\n    move-result v5\n'
    body += '''    :try_end_portkit
    .catchall {:try_start_portkit .. :try_end_portkit} :catch_portkit
    invoke-virtual {v1}, Landroid/os/Parcel;->recycle()V
    invoke-virtual {v0}, Landroid/os/Parcel;->recycle()V
'''
    body += '    return v5\n' if result == 'Z' else '    return-void\n'
    body += '''    :catch_portkit
    move-exception v5
    invoke-virtual {v1}, Landroid/os/Parcel;->recycle()V
    invoke-virtual {v0}, Landroid/os/Parcel;->recycle()V
    throw v5
.end method'''
    return body

def dispatch(sig, tx):
    params, result = types(sig)
    body = f'    :portkit_legacy_{tx}\n'
    registers = [1, 3, 4][:len(params)]
    for arg, reg in zip(params, registers):
        if arg in ['Z', 'Ljava/lang/String;', 'Ljava/util/List;']:
            read = {'Z': 'readBoolean()Z', 'Ljava/lang/String;': 'readString()Ljava/lang/String;',
                    'Ljava/util/List;': 'createStringArrayList()Ljava/util/ArrayList;'}[arg]
            body += f'    invoke-virtual {{v2}}, Landroid/os/Parcel;->{read}\n'
            body += f'    move-result{"-object" if arg.startswith("L") else ""} v{reg}\n'
        else:
            body += f'    sget-object v7, {arg}->CREATOR:Landroid/os/Parcelable$Creator;\n'
            body += '    invoke-virtual {v2, v7}, Landroid/os/Parcel;->readTypedObject(Landroid/os/Parcelable$Creator;)Ljava/lang/Object;\n'
            body += f'    move-result-object v{reg}\n    check-cast v{reg}, {arg}\n'
    body += '    invoke-virtual {v2}, Landroid/os/Parcel;->enforceNoDataAvail()V\n'
    regs = ', '.join(['v0'] + [f'v{r}' for r in registers])
    body += f'    invoke-virtual {{{regs}}}, Lcom/samsung/android/knoxguard/IKnoxGuardManager$Stub;->{sig}\n'
    if result == 'Z':
        body += '    move-result v1\n'
    body += '    invoke-virtual {v15}, Landroid/os/Parcel;->writeNoException()V\n'
    if result == 'Z':
        body += '    invoke-virtual {v15, v1}, Landroid/os/Parcel;->writeBoolean(Z)V\n'
    body += '    const/4 v1, 0x1\n    return v1\n\n'
    return body

stub_methods = methods(stub_before)
ontransact_sig = 'onTransact(ILandroid/os/Parcel;Landroid/os/Parcel;I)Z'
ontransact = stub_methods[ontransact_sig]
assert '.locals 18' in ontransact
for sig, tx in ids.items():
    assert '    :pswitch_data_0\n' in ontransact
    ontransact = ontransact.replace('    :pswitch_data_0\n', dispatch(sig, tx) + '    :pswitch_data_0\n', 1)
    ontransact = ontransact.replace('    .end packed-switch', f'        :portkit_legacy_{tx}\n    .end packed-switch', 1)
names_sig = 'getDefaultTransactionName(I)Ljava/lang/String;'
names = stub_methods[names_sig]
for sig, tx in ids.items():
    name = sig.split('(')[0]
    case = f'    :portkit_legacy_name_{tx}\n    const-string p0, "{name}"\n    return-object p0\n\n'
    names = names.replace('    :pswitch_data_0\n', case + '    :pswitch_data_0\n', 1)
    names = names.replace('    .end packed-switch', f'        :portkit_legacy_name_{tx}\n    .end packed-switch', 1)
stub_after = replace_method(stub_before, ontransact_sig, ontransact)
stub_after = replace_method(stub_after, names_sig, names)
max_sig = 'getMaxTransactionId()I'
max_method = stub_methods[max_sig].replace('const/16 p0, 0x29', f'const/16 p0, {hex(max(ids.values()) - 1)}')
stub_after = replace_method(stub_after, max_sig, max_method)
fields = '\n'.join(f'.field static final blacklist TRANSACTION_{s.split("(")[0]}:I = {hex(tx)}' for s, tx in ids.items())
stub_after = stub_after.replace('# static fields', '# static fields\n' + fields, 1)
stub.write_text(stub_after)
assert dict((n, int(v, 16)) for n, v in re.findall(r'TRANSACTION_(\w+):I = (0x[0-9a-f]+)', stub_after) if n in transactions) == transactions
proxy = only(target, 'IKnoxGuardManager$Stub$Proxy.smali')
proxy_before = methods(proxy.read_text())
proxy.write_text(proxy.read_text() + '\n\n' + '\n\n'.join(proxy_method(s, tx) for s, tx in ids.items()) + '\n')
assert all(methods(proxy.read_text())[s] == b for s, b in proxy_before.items())
default = only(target, 'IKnoxGuardManager$Default.smali')
for sig in extra:
    default.write_text(default.read_text() + f'''
.method public blacklist {sig}
    .locals 3
    new-instance v0, Landroid/os/ServiceSpecificException;
    const/16 v1, 0x5f
    const-string v2, "No legacy Knox Guard implementation"
    invoke-direct {{v0, v1, v2}}, Landroid/os/ServiceSpecificException;-><init>(ILjava/lang/String;)V
    throw v0
.end method
''')
manager = only(target, 'KnoxGuardManager.smali')
manager_before = methods(manager.read_text())
old_manager = methods(only(old, 'KnoxGuardManager.smali').read_text())
added_manager = sorted(set(old_manager) - set(manager_before))
assert len(added_manager) == 13
manager.write_text(manager.read_text() + '\n\n' + '\n\n'.join(old_manager[s] for s in added_manager) + '\n')
assert all(methods(manager.read_text())[s] == b for s, b in manager_before.items())
# Add the genuine legacy Vault API to the same DEX as the KG SDK.
added_classes = []
smali_root = manager.parents[4]
assert smali_root.name == 'smali_classes6', smali_root
for f in old.rglob('*.smali'):
    if '/RemoteLockControl/KnoxGuard/' not in str(f):
        continue
    text = f.read_text()
    descriptor = re.search(r'^\.class[^\n]* (L[^;]+;)$', text, re.M)[1]
    rel = descriptor[1:-1] + '.smali'
    assert not list(target.glob('smali*/' + rel)), rel
    dst = smali_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(f, dst)
    added_classes.append(descriptor)
result = {'status': 'OFFLINE_API_CANDIDATE_NOT_INSTALLED_NO_SERVICE_IMPLEMENTATION',
          'original_framework_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
          'existing_transaction_ids_unchanged': transactions,
          'new_transaction_ids': ids, 'sdk_methods_added': added_manager,
          'existing_manager_proxy_methods_unchanged': True,
          'legacy_vault_classes_added': added_classes,
          'pending': ['Genuine legacy service with preserved modern API semantics',
                      'Resolve current network API changes', 'Framework assemble gate',
                      'Runtime Binder and permission checks', 'Original client compatibility']}
(kit / 'inspect/framework-legacy-kg-candidate.json').write_text(json.dumps(result, indent=2) + '\n')
print('LEGACY_SDK_ADDITIONS', len(extra), 'EXISTING_BINDER_IDS_UNCHANGED', len(transactions))
print('LEGACY_VAULT_CLASSES_ADDED', len(added_classes))
print('CANDIDATE_ONLY_DO_NOT_FLASH', target)
