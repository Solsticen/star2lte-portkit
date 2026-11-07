from pathlib import Path
import shutil, subprocess
print('TOOLS')
for tool in ('clang', 'clang++', 'ld.lld', 'aarch64-linux-gnu-g++', 'patchelf'):
    print(tool, shutil.which(tool))
print('NDK_CANDIDATES')
roots=[Path('/opt'),Path('/home/mkla1111'),Path('/home/mkla1111/s9-port-build'),Path('/home/mkla1111/s9-port-build/port-kit')]
for root in roots:
    for p in root.glob('*ndk*'):print(p)
for p in [Path('/usr/lib/android-sdk/ndk'),Path('/opt/android-sdk/ndk'),Path('/home/mkla1111/Android/Sdk/ndk')]:
    if p.exists():print(p,list(p.iterdir()))
print('KERNEL_TOOLCHAIN_DIRS')
for root in (Path('/home/mkla1111/s9-port-build/port-kit/toolchains'),Path('/home/mkla1111/s9-port-build/port-kit/workspace/un1ca/prebuilts')):
    if root.exists():print(root,list(root.iterdir())[:20])
