# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: r_lld_scan_start (lld_scan.o, libbtdm_app.a, wave56).

(activity, params): allocates the 32-byte scan environment (r_ke_malloc through
r_modules_funcs_p[288], +0x1c), clears it, then for each scanning PHY in params[7] (bit 0
1M, bit 2 coded) allocates and fills a 132-byte per-PHY block and ORs the PHY's bit into
env[12] (lld_scan.o +0x116 `lbu`, +0x11e `sb` for 1M; +0x1d0/+0x1d8 for coded).

verifier-audit-02 section-btlld (P3): in every earlier case each r_ke_malloc returned the
same RET_SLOT word, so the environment and both PHY blocks were one buffer, and the second
PHY's memset wiped the bit the first had set. env[12] therefore never held the other PHY's
bit when the second was ORed in, and a store of the PHY bit alone (dropping the 1M bit) was
invisible. In the firmware the kernel heap returns distinct blocks: the environment, then
the 1M block, then the coded block (three r_ke_malloc calls in that order). These cases
return three distinct arena blocks (ENV, PHY0, PHY1 below) and scan on both PHYs, as an
extended scan enable with LE Coded and 1M scanning PHYs does (HCI LE Set Extended Scan
Parameters, Scanning_PHYs = 0x05).

The rest of each case is the searched case btdm_cases/r_lld_scan_start.json [1] (the
scan environment pointer lld_scan_env cleared, sdk_cfg_priv_opts as searched), with the
parameter block at arena 0x2b00 set to in-range values: own address type, filter policy,
per-PHY interval and window (window <= interval, in 0.625 ms units) and scan type (0
passive, 1 active).

Domain: activity 0..2, both PHYs (types 1/0, 0/1, 1/1), interval/window 0x10..0x60,
filter policy 0..1, plus one coded-only case with distinct blocks."""
from struct import pack

from btdm_app_fixtures import case_memory

ARENA = 0x400000
PARAMS = ARENA + 0x2b00
ENV, PHY0, PHY1 = ARENA + 0x3200, ARENA + 0x3240, ARENA + 0x32d0   # 32, 132 and 132 bytes


def _case(base, activity, phys, interval, window, types, own=0, policy=0, dup=0):
    import targets
    args, mem = list(targets.searched_cases("btdm_cases", "r_lld_scan_start", base))[1]
    arena = bytearray(bytes(mem))
    p = bytearray(arena[PARAMS - ARENA:PARAMS - ARENA + 0x20])
    p[6] = dup
    p[7] = phys
    p[8:12] = pack("<HH", *interval)
    p[12:16] = pack("<HH", *window)
    p[16], p[17] = types
    p[18], p[19], p[20] = own, policy, 0
    arena[PARAMS - ARENA:PARAMS - ARENA + 0x20] = p
    arena[ENV - ARENA:PHY1 - ARENA + 0x90] = bytes((0xa5 ^ j) & 0xff for j in range(PHY1 + 0x90 - ENV))
    allocs = [ENV, PHY0, PHY1] if phys & 1 else [ENV, PHY1]
    return (activity, PARAMS), case_memory(arena, getattr(mem, "overlay", ()), {"mod_slot_288": allocs})


SCENARIOS = [
    dict(activity=0, phys=5, interval=(0x10, 0x30), window=(0x10, 0x30), types=(1, 0)),
    dict(activity=1, phys=5, interval=(0x60, 0x60), window=(0x30, 0x18), types=(0, 1)),
    dict(activity=2, phys=5, interval=(0x20, 0x40), window=(0x20, 0x20), types=(1, 1), own=1, policy=1),
    dict(activity=0, phys=4, interval=(0x10, 0x30), window=(0x10, 0x30), types=(0, 1)),
]


def cases(base):
    for sc in SCENARIOS:
        yield _case(base, **sc)
