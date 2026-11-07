#!/usr/bin/env python3
"""Correct byte/page accounting in the pinned ringbuf backport.

Reference: Linux v5.8 kernel/bpf/ringbuf.c passes a byte cost to
bpf_map_charge_init. This tree instead uses bpf_map_precharge_memlock,
whose argument and map.pages are page counts (see kernel/bpf/syscall.c).
Keep the memory limit enforced; convert the same cost to pages.
"""
from pathlib import Path
import subprocess

root = Path('/home/mkla1111/s9-kernel-diagnostic')
assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip() == '914eabe7b6799ab0eb159360a5f9731dd50d0f1d'
path = root / 'kernel/bpf/ringbuf.c'
text = path.read_text()
old = '''\tstruct bpf_ringbuf_map *rb_map;
\tint err;
'''
new = '''\tstruct bpf_ringbuf_map *rb_map;
\tu64 cost;
\tint err;
'''
old_cost = '''\trb_map->map.pages = sizeof(struct bpf_ringbuf_map) +
\t\t\t     sizeof(struct bpf_ringbuf) +
\t\t\t     attr->max_entries;
'''
new_cost = '''\t/* Portkit: this backport's memlock API takes pages, not bytes. */
\tcost = sizeof(struct bpf_ringbuf_map) +
\t       sizeof(struct bpf_ringbuf) + attr->max_entries;
\trb_map->map.pages = DIV_ROUND_UP(cost, PAGE_SIZE);
'''
if new_cost not in text:
    assert text.count(old) == 1 and text.count(old_cost) == 1
    path.write_bytes(text.replace(old, new).replace(old_cost, new_cost).encode())
else:
    assert new in text
print('Ringbuf byte-to-page accounting patch ready; memlock checks retained')
