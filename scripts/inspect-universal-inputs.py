"""Read-only inventory of source trees, packaging tools and kernel outputs."""
from pathlib import Path
import json
K = Path('/home/mkla1111/s9-port-build/port-kit')
U = K/'workspace/un1ca'
W = U/'out/target/star2lte/work_dir'
print('WORK_CONFIGS', sorted(p.name for p in (W/'configs').iterdir()))
print('TOOL_PATHS', sorted(p.name for p in (U/'out/tools/bin').iterdir() if any(x in p.name for x in ('ext4','e2fs','sparse','brotli','sign','mk','simg'))))
print('PACK_SCRIPTS', [str(p.relative_to(U)) for base in ('build','scripts','unica') for p in (U/base).glob('**/*') if p.is_file() and p.suffix in ('.sh','.py') and 'embedded' not in str(p) and any(x in p.name for x in ('image','pack','make_rom','build_rom'))])
print('KERNEL_OUTPUTS', [str(p) for p in Path('/home/mkla1111').glob('s9-kernel*')])
for model in ('SM-S731B_EUX','SM-S947B_EUX','SM-G965F_PHN'):
    print('FW',model,sorted(p.name for p in (U/'out/fw'/model).iterdir()))
for name in ('system','vendor','odm'):
    root=W/name
    print('TREE',name, len(list(root.rglob('*'))))
    for rel in ('system/build.prop','build.prop','system/bin/init','system/bin/apexd','system/framework/services.jar'):
        p=root/rel
        if p.exists(): print('FILE',name,rel,p.stat().st_size)
print('FRESH_BOOTSTRAP', [str(p.relative_to(K/'workspace/fresh-g965n')) for p in (K/'workspace/fresh-g965n').rglob('*') if p.is_file() and any(x in p.name for x in ('sgdisk','linker','preflight','stage.sh'))])
