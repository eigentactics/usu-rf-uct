/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The six-argument prototype does not match the disassembly. The routine
 * consumes a0 through a7 and ten words at entry sp+0 through sp+36.
 * This definition uses all 18 arguments to match the RV32 calling sequence.
 * The routine returns the original a0 and makes no external calls.
 */
static inline void replace_bits(volatile uint32_t *word, uint32_t mask,
                                uint32_t bits)
{
    uint32_t current = *word;
    *word = (current & ~mask) | (bits & mask);
}

uint32_t rw_bt_v9_prep_et(uint32_t addr,
                        uint32_t p1, uint32_t p2, uint32_t p3,
                        uint32_t p4, uint32_t p5, uint32_t p6,
                        uint32_t p7, uint32_t p8, uint32_t p9,
                        uint32_t p10, uint32_t p11, uint32_t p12,
                        uint32_t p13, uint32_t p14, uint32_t p15,
                        uint32_t p16, uint32_t p17)
{
    volatile uint32_t *words = (volatile uint32_t *)(uintptr_t)addr;

    replace_bits(&words[0], 0x0000f800u, p1 << 11);
    replace_bits(&words[0], 0x00000400u, p2 << 10);
    replace_bits(&words[0], 0x00000200u, p3 << 9);
    replace_bits(&words[0], 0x00000100u, p4 << 8);
    replace_bits(&words[0], 0x00000080u, p5 << 7);
    replace_bits(&words[0], 0x00000040u, p6 << 6);
    replace_bits(&words[0], 0x00000038u, p7 << 3);
    replace_bits(&words[0], 0x00000007u, p8);
    replace_bits(&words[0], 0xffff0000u, p9 << 16);

    replace_bits(&words[1], 0x00000fffu, p9 >> 16);
    replace_bits(&words[1], 0x03ff0000u, p10 << 16);

    replace_bits(&words[2], 0x00007fffu, p11);
    replace_bits(&words[2], 0x80000000u, p12 << 31);
    replace_bits(&words[2], 0x7fff0000u, p13 << 16);

    replace_bits(&words[3], 0x00001f00u, p14 << 8);
    replace_bits(&words[3], 0x0000001fu, p15);
    replace_bits(&words[3], 0x1f000000u, p16 << 24);
    replace_bits(&words[3], 0x00030000u, p17 << 16);

    return addr;
}
