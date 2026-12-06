/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

/*
 * The supplied prototype names only the eight register arguments. The
 * disassembly also reads four output addresses from the incoming stack.
 * A call with only eight arguments does not supply those addresses.
 * Keep the entry stack pointer unchanged to preserve the observed ABI.
 */
__attribute__((naked))
uint32_t rw_le_rxstat_unpack(uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t, uint32_t, uint32_t)
{
    __asm__ volatile (
        "lw   a0, 0(a0)\n\t"
        "srli t1, a0, 27\n\t"
        "sw   t1, 0(a1)\n\t"
        "srli a1, a0, 25\n\t"
        "andi a1, a1, 1\n\t"
        "sw   a1, 0(a2)\n\t"
        "srli a2, a0, 24\n\t"
        "andi a2, a2, 1\n\t"
        "sw   a2, 0(a3)\n\t"
        "srli a3, a0, 23\n\t"
        "andi a3, a3, 1\n\t"
        "sw   a3, 0(a4)\n\t"
        "srli a4, a0, 22\n\t"
        "andi a4, a4, 1\n\t"
        "sw   a4, 0(a5)\n\t"
        "srli a5, a0, 21\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a6)\n\t"
        "srli a5, a0, 20\n\t"
        "andi a5, a5, 1\n\t"
        "lw   a4, 0(sp)\n\t"
        "sw   a5, 0(a7)\n\t"
        "srli a5, a0, 19\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a4)\n\t"
        "lw   a4, 4(sp)\n\t"
        "srli a5, a0, 18\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a4)\n\t"
        "lw   a4, 8(sp)\n\t"
        "srli a5, a0, 17\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a4)\n\t"
        "lw   a5, 12(sp)\n\t"
        "srli a0, a0, 16\n\t"
        "andi a0, a0, 1\n\t"
        "sw   a0, 0(a5)\n\t"
        "ret\n\t"
    );
}
