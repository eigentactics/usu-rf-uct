/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

/*
 * The machine-level interface uses four stack arguments in addition to
 * the eight register arguments in the supplied prototype. A naked entry
 * point keeps those arguments at their original offsets from sp.
 */
__attribute__((naked))
uint32_t rw_bt_v9_rxstat_unpack(uint32_t arg0, uint32_t arg1,
                               uint32_t arg2, uint32_t arg3,
                               uint32_t arg4, uint32_t arg5,
                               uint32_t arg6, uint32_t arg7)
{
    __asm__(
        "lw   t1, 0(a0)\n\t"
        "lw   a0, 8(a0)\n\t"
        "lw   t3, 12(sp)\n\t"
        "andi a0, a0, 255\n\t"
        "sw   a0, 0(t3)\n\t"
        "srli a0, t1, 27\n\t"
        "sw   a0, 0(a1)\n\t"
        "srli a1, t1, 24\n\t"
        "andi a1, a1, 1\n\t"
        "sw   a1, 0(a2)\n\t"
        "srli a2, t1, 23\n\t"
        "andi a2, a2, 1\n\t"
        "sw   a2, 0(a3)\n\t"
        "srli a3, t1, 22\n\t"
        "andi a3, a3, 1\n\t"
        "sw   a3, 0(a4)\n\t"
        "srli a4, t1, 21\n\t"
        "andi a4, a4, 1\n\t"
        "sw   a4, 0(a5)\n\t"
        "srli a5, t1, 20\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a6)\n\t"
        "srli a5, t1, 19\n\t"
        "andi a5, a5, 1\n\t"
        "lw   a4, 0(sp)\n\t"
        "sw   a5, 0(a7)\n\t"
        "srli a5, t1, 18\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a4)\n\t"
        "lw   a4, 4(sp)\n\t"
        "srli a5, t1, 17\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a4)\n\t"
        "lw   a5, 8(sp)\n\t"
        "srli t1, t1, 16\n\t"
        "andi t1, t1, 1\n\t"
        "sw   t1, 0(a5)\n\t"
        "ret\n\t"
    );
}
