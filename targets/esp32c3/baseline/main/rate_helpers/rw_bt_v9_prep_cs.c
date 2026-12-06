/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline void put_field(volatile alias_u32 *word, uint32_t mask,
                             uint32_t bits)
{
    *word = (*word & ~mask) | (bits & mask);
}

/*
 * The machine-code entry also consumes a7 and 36 words from the incoming
 * stack. Tail-transfer without changing sp or the argument registers.
 */
__attribute__((__naked__))
uint32_t rw_bt_v9_prep_cs(uint32_t a0, uint32_t a1, uint32_t a2,
                         uint32_t a3, uint32_t a4, uint32_t a5,
                         uint32_t a6)
{
    __asm__ volatile ("tail rw_bt_v9_prep_cs_impl");
}

__attribute__((__used__, __noinline__, __visibility__("hidden")))
uint32_t rw_bt_v9_prep_cs_impl(
    uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3,
    uint32_t a4, uint32_t a5, uint32_t a6, uint32_t a7,
    uint32_t s0,   uint32_t s4,   uint32_t s8,   uint32_t s12,
    uint32_t s16,  uint32_t s20,  uint32_t s24,  uint32_t s28,
    uint32_t s32,  uint32_t s36,  uint32_t s40,  uint32_t s44,
    uint32_t s48,  uint32_t s52,  uint32_t s56,  uint32_t s60,
    uint32_t s64,  uint32_t s68,  uint32_t s72,  uint32_t s76,
    uint32_t s80,  uint32_t s84,  uint32_t s88,  uint32_t s92,
    uint32_t s96,  uint32_t s100, uint32_t s104, uint32_t s108,
    uint32_t s112, uint32_t s116, uint32_t s120, uint32_t s124,
    uint32_t s128, uint32_t s132, uint32_t s136, uint32_t s140)
{
    volatile alias_u32 *p = (volatile alias_u32 *)(uintptr_t)a0;

    put_field(p + 0, 0x0000001fu, a1);
    put_field(p + 0, 0x00000080u, a2 << 7);
    put_field(p + 0, 0x00000100u, a3 << 8);
    put_field(p + 0, 0x00000200u, a4 << 9);
    put_field(p + 0, 0x00000400u, a5 << 10);
    put_field(p + 0, 0x00007000u, a6 << 12);
    put_field(p + 0, 0xffff0000u, a7 << 16);

    put_field(p + 1, 0x00000fffu, a7 >> 16);
    put_field(p + 1, 0x001f0000u, s0 << 16);
    put_field(p + 1, 0x07000000u, s4 << 24);
    put_field(p + 1, 0x08000000u, s8 << 27);
    put_field(p + 1, 0x10000000u, s12 << 28);
    put_field(p + 1, 0x20000000u, s16 << 29);
    put_field(p + 1, 0x40000000u, s20 << 30);
    put_field(p + 1, 0x80000000u, s24 << 31);

    p[2] = s28;
    put_field(p + 3, 0x0000ffffu, s32);
    put_field(p + 3, 0xffff0000u, s36 << 16);

    put_field(p + 4, 0x0000ffffu, s36 >> 16);
    put_field(p + 4, 0x00030000u, s40 << 16);
    put_field(p + 4, 0xffc00000u, s44 << 22);

    put_field(p + 5, 0x000000ffu, s48);
    put_field(p + 5, 0x00007f00u, s52 << 8);
    put_field(p + 5, 0x00008000u, s56 << 15);
    put_field(p + 5, 0x00030000u, s60 << 16);
    put_field(p + 5, 0x00040000u, s64 << 18);
    put_field(p + 5, 0x00080000u, s68 << 19);
    put_field(p + 5, 0x00400000u, s72 << 22);
    put_field(p + 5, 0x00800000u, s76 << 23);
    put_field(p + 5, 0x03000000u, s80 << 24);
    put_field(p + 5, 0x04000000u, s84 << 26);
    put_field(p + 5, 0x08000000u, s88 << 27);
    put_field(p + 5, 0xc0000000u, s92 << 30);

    put_field(p + 6, 0x00001fffu, s96);
    put_field(p + 6, 0x00008000u, s100 << 15);
    put_field(p + 6, 0x7fff0000u, s104 << 16);

    p[7] = s108;
    p[8] = s112;

    put_field(p + 9, 0x00007fffu, s116);
    put_field(p + 9, 0x00ff0000u, s120 << 16);
    put_field(p + 9, 0xff000000u, s124 << 24);

    put_field(p + 10, 0x00001fffu, s128);
    put_field(p + 10, 0xffff0000u, s132 << 16);

    put_field(p + 11, 0x000000ffu, s136);
    put_field(p + 11, 0x0000ff00u, s140 << 8);

    return a0;
}
