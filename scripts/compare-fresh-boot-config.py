import gzip
import json
import struct
from pathlib import Path
R=Path('outputs/debug-20261007/fresh-flash')
configs={}
for name, path in [('F',R/'baseline/boot.img'),('N',R/'local-payload/boot.img')]:
    data=path.read_bytes(); fields=struct.unpack_from('<10I',data,8)
    kernel=data[fields[7]:fields[7]+fields[0]]
    start=kernel.index(b'IKCFG_ST')+8;end=kernel.index(b'IKCFG_ED',start)
    config=gzip.decompress(kernel[start:end]).decode()
    configs[name]=dict(line.split('=',1) for line in config.splitlines() if line.startswith('CONFIG_') and '=' in line)
diff={key:{'F':configs['F'].get(key),'N':configs['N'].get(key)} for key in sorted(set(configs['F'])|set(configs['N'])) if configs['F'].get(key)!=configs['N'].get(key)}
required=['CONFIG_USB_CONFIGFS','CONFIG_USB_CONFIGFS_F_FS','CONFIG_USB_DWC3','CONFIG_SECURITY_SELINUX','CONFIG_BPF_SYSCALL','CONFIG_CGROUPS','CONFIG_CPUSETS']
result={'differences':diff,'required':{key:configs['N'].get(key) for key in required}}
(R/'boot-config-comparison.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
