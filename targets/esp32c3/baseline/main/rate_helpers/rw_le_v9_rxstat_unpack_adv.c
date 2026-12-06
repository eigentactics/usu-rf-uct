/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

/*
 * The eight declared arguments occupy a0–a7. The original entry point
 * also reads three output addresses from the incoming stack at offsets
 * 0, 4, and 8. A naked entry point preserves access to those slots.
 */
__attribute__((naked))
uint32_t rw_le_v9_rxstat_unpack_adv(uint32_t, uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t, uint32_t)
{
    __asm__ volatile (
        "lw   t1, 0(a0)\n\t"
        "lw   t3, 4(a0)\n\t"
        "lw   t4, 8(sp)\n\t"
        "srli t3, t3, 16\n\t"
        "andi t3, t3, 255\n\t"
        "sw   t3, 0(t4)\n\t"

        "lw   a0, 12(a0)\n\t"
        "srli a0, a0, 11\n\t"
        "andi a0, a0, 31\n\t"
        "sw   a0, 0(a1)\n\t"

        "srli a1, t1, 20\n\t"
        "andi a1, a1, 1\n\t"
        "sw   a1, 0(a2)\n\t"
        "srli a2, t1, 17\n\t"
        "andi a2, a2, 16\n\t"
        "sw   a2, 0(a3)\n\t"
        "srli a3, t1, 23\n\t"
        "andi a3, a3, 1\n\t"
        "sw   a3, 0(a5)\n\t"
        "srli a5, t1, 22\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a4)\n\t"
        "srli a5, t1, 19\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a6)\n\t"
        "srli a5, t1, 18\n\t"
        "andi a5, a5, 1\n\t"
        "lw   a4, 0(sp)\n\t"
        "sw   a5, 0(a7)\n\t"
        "srli a5, t1, 21\n\t"
        "andi a5, a5, 1\n\t"
        "sw   a5, 0(a4)\n\t"
        "lw   a5, 4(sp)\n\t"
        "srli t1, t1, 16\n\t"
        "andi t1, t1, 1\n\t"
        "sw   t1, 0(a5)\n\t"
        "ret\n\t"
    );
}
