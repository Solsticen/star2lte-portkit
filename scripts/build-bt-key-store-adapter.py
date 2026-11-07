"""Build a real Bluetooth storage adapter and retarget four private ABI imports.

Offline candidate only. Preserve every native executable section of V5.
"""
from pathlib import Path
import hashlib, json, re, shutil, struct, subprocess

k=Path('/home/mkla1111/s9-port-build/port-kit')
base=k/'inspect/bluetooth-restore-20261008'
o=base/'key-store-v6';o.mkdir(exist_ok=True)
compiler=k/'workspace/native-build-tools/android-ndk-r30/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android28-clang++'
source=k/'native/bluetooth-key-store/BtKeyStorage.cpp'
library=o/'libportkit_btstore.so'
subprocess.run([str(compiler),'-std=c++17','-O2','-fPIC','-shared','-fno-exceptions','-fno-rtti',
                '-fvisibility=hidden','-fstack-protector-strong','-nostdlib++',
                '-Werror','-Wall','-Wextra','-Wl,-z,relro,-z,now,-z,noexecstack',
                '-Wl,-soname,libportkit_btstore.so',str(source),'-ldl','-llog','-o',str(library)],check=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original=base/'libbluetooth_jni-legacy-controller-v5.so'
assert sha(original)=='03d60ed52c8f52671309903962427ef2311119b462d9660661008cfa02ff7d89'
target=o/'libbluetooth_jni-android-keystore-v6.so'
shutil.copyfile(original,target)
mapping={
    '_ZN18VaultKeeperManager11getInstanceEv':'_ZN12BtKeyStorage11getInstanceEv',
    '_ZN18VaultKeeperManager12freeInstanceEv':'_ZN12BtKeyStorage12freeInstanceEv',
    '_ZN18VaultKeeperManager4readEiPcPi':'_ZN12BtKeyStorage4readEiPcPi',
    '_ZN18VaultKeeperManager5writeEiPci':'_ZN12BtKeyStorage5writeEiPci'
}
exports=subprocess.check_output(['readelf','--dyn-syms','-W',str(library)],text=True)
assert all(name in exports and re.search(r'GLOBAL\s+DEFAULT\s+\d+\s+'+re.escape(name),exports) for name in mapping.values())
symbolMap=o/'symbol-map.txt';symbolMap.write_text(''.join(a+' '+b+'\n' for a,b in mapping.items()))
subprocess.run(['patchelf','--replace-needed','libvkmanager.so','libportkit_btstore.so',str(target)],check=True)
subprocess.run(['patchelf','--rename-dynamic-symbols',str(symbolMap),str(target)],check=True)
content=target.read_bytes()
assert content.count(b'vkSupport')==3
target.write_bytes(content.replace(b'vkSupport',b'ksSupport'))
def executable_sections(path):
    data=path.read_bytes();offset=struct.unpack_from('<Q',data,40)[0]
    stride,count,namesIndex=struct.unpack_from('<HHH',data,58)
    sec=lambda n:struct.unpack_from('<IIQQQQIIQQ',data,offset+n*stride)
    names=sec(namesIndex);strings=data[names[4]:names[4]+names[5]]
    result={}
    for n in range(count):
        row=sec(n)
        if row[2]&4:
            name=strings[row[0]:].split(b'\0',1)[0].decode()
            result[name]=hashlib.sha256(data[row[4]:row[4]+row[5]]).hexdigest()
    return result
assert executable_sections(original)==executable_sections(target)
needed=lambda p:subprocess.check_output(['patchelf','--print-needed',str(p)],text=True).splitlines()
assert needed(target)==['libportkit_btstore.so' if name=='libvkmanager.so' else name for name in needed(original)]
symbols=subprocess.check_output(['readelf','--dyn-syms','-W',str(target)],text=True)
assert all(a not in symbols and b in symbols for a,b in mapping.items())
report=dict(status='OFFLINE_CANDIDATE_NOT_INSTALLED',source_sha256=sha(source),
            native_before_sha256=sha(original),native_after_sha256=sha(target),
            adapter_sha256=sha(library),adapter_needed=needed(library),
            executable_sections_unchanged=True,renamed_private_imports=mapping,
            backend='Actual Android Keystore AES/GCM with non-exportable hardware key; Bluetooth UID1002 only',
            no_registered_vaultkeeper_service=True,no_protected_device_state_payload=True,
            local_debug_label='ksSupport; no Samsung VaultKeeper capability claimed',
            runtime_jvm_and_tee_test='NOT_RUN',native_read_buffer_contract_audit='PENDING')
(o/'build-lock.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2),flush=True)
