# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_ke_free (ke_mem.o, libbtdm_app.a, wave55).

(ptr): returns a kernel heap block to its heap's address-ordered free list, merging
with the neighbouring free blocks. Used block: ptr - 4 u16 marker 0x8338, ptr - 2 u16
size. Free block: +0 u16 marker 0xa55a, +2 size, +4 next, +8 previous.
Model (R = 0x427000): heap blocks at R+0x100..; ke_env (wave55 LAYOUT 0x411500) +24 +
4 h the free-list head of heap h; r_modules_funcs_p[75] (r_ke_is_in_heap(heap, ptr))
answered per call. Observation: the heap area and ke_env's heads compared.
Domain: well-formed heaps (sorted lists, consistent sizes); two labelled defensive
cases (a bad used-block marker, a corrupted free-block marker) that reach retail's
assertions and then continue. Inputs that make retail loop forever (a heap whose list
is empty while the block is in it) or store through NULL (no heap, or a block below
the first free block) are excluded."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
R = 0x427000
H = R + 0x100
KE_ENV = ARENA + 70912
EXTRA_COMPARE = ((H, 0x200), (KE_ENV + 24, 16))


def free_blk(addr, size, nxt=0, prev=0, marker=0xa55a):
    return addr, pack("<HHII", marker, size, nxt, prev)


def used_blk(addr, size, marker=0x8338):
    return addr, pack("<HH", marker, size) + bytes(range(0x30, 0x30 + 12))


def _case(base, block, size, frees, heap=0, in_heap=None, marker=0x8338):
    args, mem = base[0]
    heads = [0, 0, 0, 0]
    heads[heap] = frees[0][0] if frees else 0
    overlay = [(H, bytes(0x200)), (KE_ENV + 24, pack("<4I", *heads))]
    for f in frees:
        overlay.append(free_blk(*f))
    overlay.append(used_blk(block, size, marker))
    hits = in_heap or ([0] * heap + [1])
    return (block + 4,), case_memory(mem, overlay, {"mod_slot_300": hits})


SCENARIOS = [
    # Merge with the previous free block only.
    dict(block=H + 0x20, size=0x20, frees=[(H, 0x20, H + 0x80), (H + 0x80, 0x20, 0, H)]),
    # Merge with the previous and the following block (three into one), next has a successor.
    dict(block=H + 0x20, size=0x20, frees=[(H, 0x20, H + 0x40), (H + 0x40, 0x20, H + 0xa0, H),
                                           (H + 0xa0, 0x10, 0, H + 0x40)]),
    # ... following block is the last.
    dict(block=H + 0x20, size=0x20, frees=[(H, 0x20, H + 0x40), (H + 0x40, 0x20, 0, H)]),
    # Insert between two free blocks, no merge.
    dict(block=H + 0x40, size=0x20, frees=[(H, 0x10, H + 0x80), (H + 0x80, 0x20, 0, H)]),
    # Insert and merge with the following block, which has a successor.
    dict(block=H + 0x40, size=0x20, frees=[(H, 0x10, H + 0x60), (H + 0x60, 0x20, H + 0xc0, H),
                                           (H + 0xc0, 0x10, 0, H + 0x60)]),
    # Insert and merge with the following, last block.
    dict(block=H + 0x40, size=0x20, frees=[(H, 0x10, H + 0x60), (H + 0x60, 0x20, 0, H)]),
    # Append after the last free block.
    dict(block=H + 0x80, size=0x20, frees=[(H, 0x10, H + 0x40), (H + 0x40, 0x10, 0, H)]),
    # Third heap.
    dict(block=H + 0x20, size=0x20, frees=[(H, 0x20)], heap=2),
    # Bad used-block marker (labelled, retail asserts and continues).
    dict(block=H + 0x20, size=0x20, frees=[(H, 0x20)], marker=0x1234),
    # Corrupted free-block marker (labelled).
    dict(block=H + 0x40, size=0x20, frees=[(H, 0x10, H + 0x80), (H + 0x80, 0x20, 0, H, 0x0bad)]),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
