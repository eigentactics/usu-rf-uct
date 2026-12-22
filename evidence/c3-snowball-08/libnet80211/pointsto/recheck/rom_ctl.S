# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-recheck controls for the other ROM-reading tools: the load_rom addend pattern (`lui 0x3fce0` + negative
# immediate). Linked at ROM addresses by controls-othertools.sh. The right addresses are 0x3fcdf968 (p_set,
# -1688) and 0x3fcdf86c (net80211_funcs, -1940); the old load_rom model put them 0x698 / 0x794 bytes higher,
# i.e. 0x3fce0000 for both.
        .section .text,"ax",@progbits
        .globl rom_set
        .type rom_set,@function
rom_set:                        # *(p_set) = a0
        lui a5,0x3fce0
        sw a0,-1688(a5)
        ret
        .size rom_set, .-rom_set
        .globl rom_slot
        .type rom_slot,@function
rom_slot:                       # net80211_funcs->slot 8 (a0)
        lui a5,0x3fce0
        lw a5,-1940(a5)
        lw a5,8(a5)
        jr a5
        .size rom_slot, .-rom_slot
