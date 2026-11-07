#!/usr/bin/env python3
from pathlib import Path

root = Path('/home/mkla1111/s9-kernel-diagnostic')
path = root / 'drivers/Kconfig'
data = path.read_text()
line = 'source "drivers/kernelsu/Kconfig"'
if line in data:
    assert data.count(line) == 1
    assert not (root / 'drivers/kernelsu/Kconfig').exists()
    data = data.replace(line, '# Portkit diagnostic: upstream KernelSU symlink target is absent.\n'
                            '# KernelSU is disabled in the diagnostic configuration.')
    path.write_text(data)
print('Disabled dangling KernelSU Kconfig include for this non-KSU diagnostic build')
path = root / 'Makefile'
data = path.read_text()
for line in ('KBUILD_CFLAGS  += -mfloat-abi=hard',
             'KBUILD_AFLAGS  += -mfloat-abi=hard',
             'KBUILD_LDFLAGS  += -mllvm -float-abi=hard'):
    if line in data:
        assert data.count(line) == 1
        data = data.replace(line, '# Portkit: ARM64 ABI has no -mfloat-abi switch.')
path.write_text(data)
print('Removed invalid ARM32 float ABI flags from ARM64 build')
start = 'KBUILD_CFLAGS\t+= -mllvm -aggressive-ext-opt'
end = 'ifdef CONFIG_LLVM_POLLY'
if start in data:
    assert data.count(start) == 1
    begin, finish = data.index(start), data.index(end, data.index(start))
    data = data[:begin] + '# Portkit diagnostic: use standard -O2, omit nonportable LLVM tuning.\n\n' + data[finish:]
    path.write_text(data)
path = root / 'scripts/android-major-version.sh'
data = path.read_text().replace("egrep -q", "grep -Eq")
path.write_text(data)
print('Omitted private LLVM optimization flags and updated equivalent grep syntax')
path = root / 'arch/arm64/kernel/vdso32/Makefile'
data = path.read_text()
old = 'VDSO_LDFLAGS += $(call cc32-ldoption,-fuse-ld=bfd)'
new = ('ifeq ($(LLVM),1)\n'
       '# Portkit: use the ARM-capable LLVM linker with LLVM compilation.\n'
       'VDSO_LDFLAGS += -fuse-ld=lld\n'
       'else\n' + old + '\nendif')
if '# Portkit: use the ARM-capable LLVM linker' not in data:
    assert data.count(old) == 1
    path.write_text(data.replace(old, new))
print('Selected lld for ARM32 vDSO in LLVM builds')
path = root / 'arch/arm64/kernel/vdso/Makefile'
data = path.read_text()
old = 'ldflags-y := -shared -nostdlib -soname=linux-vdso.so.1 --hash-style=sysv --build-id -n -T'
if old in data:
    assert data.count(old) == 1
    path.write_text(data.replace(old, 'LDFLAGS_vdso.so.dbg := -shared -nostdlib -soname=linux-vdso.so.1 --hash-style=sysv --build-id -n -T'))
print('Scoped vDSO shared-link flags to its shared-library target')
path = root / 'drivers/soc/samsung/sec_dummy.c'
data = path.read_text()
groups = {
    'EXYNOS_SNAPSHOT': ['dump_callbacks', 'exynos_ss_save_log'],
    'SEC_DEBUG': ['__debug_sj_lock', 'sec_debug_save_die_info',
                  'sec_debug_save_panic_info', 'sec_debug_irq_sched_log'],
    'SEC_DEBUG_EXTRA_INFO': ['sec_debug_set_extra_info_rvd1'],
}
if 'Portkit: omit dummy definitions' not in data:
    for option, names in groups.items():
        for name in names:
            lines = data.splitlines(keepends=True)
            matches = [line for line in lines if line.startswith('ALIGN8 ') and name in line]
            assert len(matches) == 1, name
            line = matches[0]
            data = data.replace(line, f'#ifndef CONFIG_{option}\n' + line + '#endif\n')
    data = '/* Portkit: omit dummy definitions when real debug code is enabled. */\n' + data
    path.write_text(data)
print('Guarded Samsung dummy symbols by their real implementation config')
path = root / 'kernel/Makefile'
data = path.read_text()
old = '$(obj)/config_data.gz: arch/arm64/configs/stock_defconfig FORCE'
new = '$(obj)/config_data.gz: $(KCONFIG_CONFIG) FORCE'
if old in data:
    assert data.count(old) == 1
    path.write_text(data.replace(old, new))
print('Embedded the actual build configuration instead of stock_defconfig')
