# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_llc_start (llc.o, libbtdm_app.a, wave55).

(link, params, features): allocates the link's 76-byte LLC environment with r_ke_malloc
(r_modules_funcs_p[288](76, 0)), records it in llc_env[link] and initialises it. The
flags byte env[68] is a read-modify-write (+0x88 `lbu`, +0x94 `andi a5,a5,-16`, +0x96
`sb`): bits 0..3 (the local and remote LLCP states, read as `& 3` and cleared with
`& ~0xc` by llc.o, llc_hci.o, llc_llcp.o and the procedure members) are cleared and bits
4..7 are kept.

verifier-audit-02 section-btlld (P3): the block every earlier case allocated is a generic
argument buffer whose bytes are 0..3, so bits 4..7 of env[68] were always 0 and storing 0
instead of `flags & 0xf0` was invisible. r_ke_malloc does not clear the block it returns
(ke_mem.o r_ke_malloc has no memset; r_ke_msg_alloc, by contrast, calls memset at +0x62),
so the byte holds whatever the heap block last held: a block reused from an earlier
allocation, such as the previous connection's environment freed at disconnection. These
cases return such a block, with earlier contents in all 76 bytes and bits 4..7 of byte 68
set.

The rest of each case is the searched case btdm_cases/r_llc_start.json [2] (link 0, the
success path: plf_slot_56's limits, the r_ip_funcs_p[313] defaults and the parameter
block as searched), with the environment block at arena 0x2c00 (that case's r_ke_malloc
result) replaced.

Domain: three earlier block contents (byte 68 = 0x5f, 0xa1, 0xf3)."""
ARENA = 0x400000
BLOCK = 0x2c00            # mod_slot_288's result in the searched case


def _case(base, seed, flags):
    import targets
    from btdm_app_fixtures import case_memory
    args, mem = list(targets.searched_cases("btdm_cases", "r_llc_start", base))[2]
    arena = bytearray(bytes(mem))
    block = bytearray(((j * 29 + seed) & 0xff) for j in range(76))
    block[68] = flags
    arena[BLOCK:BLOCK + 76] = block
    return args, case_memory(arena, getattr(mem, "overlay", ()), dict(mem.ret_by_cb))


def cases(base):
    for seed, flags in ((0x11, 0x5f), (0x80, 0xa1), (0xc3, 0xf3)):
        yield _case(base, seed, flags)
