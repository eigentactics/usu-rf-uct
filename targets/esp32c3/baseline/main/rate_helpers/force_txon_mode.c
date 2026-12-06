/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern void **g_phyFuns;

/*
 * The public prototype names two arguments, but the original also consumes
 * the incoming a2. Use a naked entry point to preserve that register and
 * tail-dispatch without imposing a C prototype on the callback.
 */
__attribute__((naked))
uint32_t force_txon_mode(uint32_t enable __attribute__((unused)),
                         uint32_t mode __attribute__((unused)))
{
    __asm__(
        /* Sample the source field before changing either register. */
        "lui   a4, 0x60006\n\t"
        "lw    a5, 0(a4)\n\t"
        "lw    a4, 272(a4)\n\t"
        "li    a3, -12289\n\t"
        "and   a4, a4, a3\n\t"
        "srli  a5, a5, 18\n\t"
        "li    a3, 0x3000\n\t"
        "bnez  a1, 1f\n\t"
        "li    a3, 0\n\t"
        "1:\n\t"
        "or    a4, a4, a3\n\t"
        "lui   a3, 0x60006\n\t"
        "sw    a4, 272(a3)\n\t"

        /* Update bit 1, then reread before updating bits 17:10. */
        "lw    a4, 0(a3)\n\t"
        "snez  a6, a0\n\t"
        "slli  a6, a6, 1\n\t"
        "andi  a4, a4, -3\n\t"
        "or    a4, a4, a6\n\t"
        "sw    a4, 0(a3)\n\t"
        "lw    a4, 0(a3)\n\t"
        "li    a3, 0xfffc03ff\n\t"
        "and   a4, a4, a3\n\t"
        "andi  a5, a5, 255\n\t"
        "beqz  a1, 2f\n\t"
        "addi  a2, a2, 16\n\t"
        "2:\n\t"
        "add   a5, a5, a2\n\t"
        "slli  a5, a5, 10\n\t"
        "li    a3, 0x3fc00\n\t"
        "and   a5, a5, a3\n\t"
        "or    a5, a5, a4\n\t"
        "lui   a4, 0x60006\n\t"
        "sw    a5, 0(a4)\n\t"

        /* Slot 50 on ILP32; the callback returns directly to our caller. */
        "lui   a5, %%hi(g_phyFuns)\n\t"
        "lw    a5, %%lo(g_phyFuns)(a5)\n\t"
        "lw    t1, 200(a5)\n\t"
        "jr    t1\n\t"
        : : :
    );
}
