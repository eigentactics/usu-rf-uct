/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_init_cs(uint32_t);

/*
 * The binary entry point consumes a0–a7 and seven stack words, despite
 * the one-argument declaration. Use a separate C identifier to bind the
 * full RV32 argument layout to the original linker symbol.
 */
uint32_t rw_le_init_cs_entry(
    uint32_t p0,  uint32_t p1,  uint32_t p2,  uint32_t p3,
    uint32_t p4,  uint32_t p5,  uint32_t p6,  uint32_t p7,
    uint32_t p8,  uint32_t p9,  uint32_t p10, uint32_t p11,
    uint32_t p12, uint32_t p13, uint32_t p14) __asm__("rw_le_init_cs");

static inline void write_field(volatile uint32_t *word,
                               uint32_t mask, uint32_t bits)
{
    uint32_t old = *word;
    *word = (old & ~mask) | (bits & mask);
}

uint32_t rw_le_init_cs_entry(
    uint32_t p0,  uint32_t p1,  uint32_t p2,  uint32_t p3,
    uint32_t p4,  uint32_t p5,  uint32_t p6,  uint32_t p7,
    uint32_t p8,  uint32_t p9,  uint32_t p10, uint32_t p11,
    uint32_t p12, uint32_t p13, uint32_t p14)
{
    volatile uint32_t *const cs = (volatile uint32_t *)(uintptr_t)0x3ffb0200u;

    for (unsigned i = 0; i < 7; ++i)
        cs[i] = 0;
    cs[7] = UINT32_MAX;
    cs[8] = 0x251fu;
    for (unsigned i = 9; i <= 24; ++i)
        cs[i] = 0;
    cs[27] = 0;

    write_field(&cs[0], 0x0000001fu, p0);
    write_field(&cs[1], 0xffff0000u, p1 << 16);
    write_field(&cs[2], 0x0000ffffu, p1 >> 16);
    write_field(&cs[2], 0xffff0000u, p2 << 16);
    write_field(&cs[3], 0x000000ffu, p2 >> 16);
    write_field(&cs[3], 0x00010000u, p3 << 16);
    write_field(&cs[3], 0x00020000u, p4 << 17);
    write_field(&cs[3], 0x00040000u, p5 << 18);
    write_field(&cs[3], 0xff000000u, p6 << 24);
    write_field(&cs[4], 0x0000003fu, p7);
    write_field(&cs[4], 0x00001f00u, p8 << 8);
    write_field(&cs[4], 0x00008000u, p9 << 15);
    write_field(&cs[4], 0x00ff0000u, p10 << 16);
    write_field(&cs[5], 0x00008000u, p11 << 15);
    write_field(&cs[5], 0x00003fffu, p12);
    write_field(&cs[5], 0x7fff0000u, p13 << 16);

    uint32_t result = (cs[6] & 0x0000ffffu) | (p14 << 16);
    cs[6] = result;
    cs[8] = (cs[8] & 0xff00ffffu) | 0x00c80000u;

    return result;
}
