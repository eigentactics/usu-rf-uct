/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

/*
 * The eight-argument prototype does not describe all of the original
 * routine's inputs. It also reads words at entry sp+0, sp+4, and sp+8,
 * and a halfword at entry sp+12. A naked entry keeps those offsets
 * intact. Callers must supply those stack slots as in the original ABI.
 */
__attribute__((naked))
uint32_t rw_init_tx_descriptor(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t, uint32_t)
{
    __asm__(
        "andi a2, a2, 1\n\t"
        "slli a2, a2, 25\n\t"
        "andi a3, a3, 1\n\t"
        "slli a3, a3, 24\n\t"
        "or a3, a3, a2\n\t"
        "andi a4, a4, 1\n\t"
        "slli a4, a4, 23\n\t"
        "or a3, a3, a4\n\t"
        "andi a5, a5, 15\n\t"
        "slli a5, a5, 19\n\t"
        "or a3, a3, a5\n\t"
        "li t0, 0x7fff\n\t"
        "and a1, a1, t0\n\t"
        "or a3, a3, a1\n\t"
        "andi a6, a6, 7\n\t"
        "slli a6, a6, 16\n\t"
        "or a3, a3, a6\n\t"

        "andi a5, a7, 0x3ff\n\t"
        "slli a5, a5, 3\n\t"
        "lw t0, 8(sp)\n\t"
        "lw t1, 0(sp)\n\t"
        "slli t0, t0, 16\n\t"
        "or a5, a5, t0\n\t"
        "lw t0, 4(sp)\n\t"
        "andi t0, t0, 3\n\t"
        "or a5, a5, t0\n\t"
        "andi t1, t1, 1\n\t"
        "slli t1, t1, 2\n\t"
        "or a5, a5, t1\n\t"

        "sw a3, 0(a0)\n\t"
        "sw a5, 4(a0)\n\t"
        "lw a5, 8(a0)\n\t"
        "lui t0, 0xffff0\n\t"
        "and a5, a5, t0\n\t"
        "lhu t0, 12(sp)\n\t"
        "or a5, a5, t0\n\t"
        "sw a5, 8(a0)\n\t"
        "ret\n\t"
    );
}
