/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly uses eight register arguments and 35 incoming stack
 * arguments, so the supplied seven-argument prototype is incomplete.
 * The stack_N parameters below correspond to byte offsets N from entry sp.
 * Callers must use this full prototype. The function returns unchanged a0.
 */

static inline void write_field(volatile uint32_t *word, uint32_t mask,
                               unsigned shift, uint32_t value)
{
    uint32_t old = *word;
    *word = (old & ~mask) | ((value << shift) & mask);
}

uint32_t rw_le_v9_prep_cs(
    uint32_t base, uint32_t reg_a1, uint32_t reg_a2, uint32_t reg_a3,
    uint32_t reg_a4, uint32_t reg_a5, uint32_t reg_a6, uint32_t reg_a7,
    uint32_t stack_0,   uint32_t stack_4,   uint32_t stack_8,
    uint32_t stack_12,  uint32_t stack_16,  uint32_t stack_20,
    uint32_t stack_24,  uint32_t stack_28,  uint32_t stack_32,
    uint32_t stack_36,  uint32_t stack_40,  uint32_t stack_44,
    uint32_t stack_48,  uint32_t stack_52,  uint32_t stack_56,
    uint32_t stack_60,  uint32_t stack_64,  uint32_t stack_68,
    uint32_t stack_72,  uint32_t stack_76,  uint32_t stack_80,
    uint32_t stack_84,  uint32_t stack_88,  uint32_t stack_92,
    uint32_t stack_96,  uint32_t stack_100, uint32_t stack_104,
    uint32_t stack_108, uint32_t stack_112, uint32_t stack_116,
    uint32_t stack_120, uint32_t stack_124, uint32_t stack_128,
    uint32_t stack_132, uint32_t stack_136)
{
    volatile uint32_t *cs = (volatile uint32_t *)(uintptr_t)base;

    write_field(&cs[0], 0x0000001fu,  0, reg_a1);
    write_field(&cs[0], 0x00000100u,  8, reg_a2);
    write_field(&cs[0], 0x00000200u,  9, reg_a3);
    write_field(&cs[0], 0x00000400u, 10, reg_a4);
    write_field(&cs[0], 0x001f0000u, 16, reg_a5);
    write_field(&cs[0], 0x00800000u, 23, reg_a6);
    write_field(&cs[0], 0x01000000u, 24, reg_a7);
    write_field(&cs[0], 0x02000000u, 25, stack_0);
    write_field(&cs[0], 0x04000000u, 26, stack_4);
    write_field(&cs[0], 0x08000000u, 27, stack_8);

    write_field(&cs[1], 0x00000003u,  0, stack_12);
    write_field(&cs[1], 0x0000000cu,  2, stack_16);
    write_field(&cs[1], 0x00000030u,  4, stack_20);
    write_field(&cs[1], 0x00000f00u,  8, stack_24);
    write_field(&cs[1], 0x0000f000u, 12, stack_28);
    write_field(&cs[1], 0xffff0000u, 16, stack_32);

    write_field(&cs[2], 0x0000ffffu,  0, stack_32 >> 16);
    write_field(&cs[2], 0xffff0000u, 16, stack_36);

    cs[3] = stack_40;
    write_field(&cs[4], 0x00ffffffu,  0, stack_44);

    write_field(&cs[5], 0x003f0000u, 16, stack_48);
    write_field(&cs[5], 0x1f000000u, 24, stack_52);
    write_field(&cs[5], 0x40000000u, 30, stack_56);
    write_field(&cs[5], 0x80000000u, 31, stack_60);

    write_field(&cs[6], 0x000000ffu,  0, stack_64);
    write_field(&cs[6], 0x00000200u,  9, stack_68);
    write_field(&cs[6], 0x00000400u, 10, stack_72);
    write_field(&cs[6], 0x00000800u, 11, stack_76);
    write_field(&cs[6], 0x00001000u, 12, stack_80);
    write_field(&cs[6], 0x00002000u, 13, stack_84);
    write_field(&cs[6], 0x00004000u, 14, stack_88);
    write_field(&cs[6], 0x00008000u, 15, stack_92);
    write_field(&cs[6], 0x7fff0000u, 16, stack_96);
    write_field(&cs[6], 0x80000000u, 31, stack_100);

    write_field(&cs[7], 0x00007fffu,  0, stack_104);
    write_field(&cs[7], 0xffff0000u, 16, stack_108);
    write_field(&cs[8], 0x0000ffffu,  0, stack_112);

    write_field(&cs[9], 0x00e00000u, 21, stack_116);
    write_field(&cs[9], 0xfc000000u, 26, stack_120);

    write_field(&cs[10], 0x000000ffu,  0, stack_124);
    write_field(&cs[10], 0x1fff0000u, 16, stack_128);

    cs[11] = stack_132;
    write_field(&cs[12], 0x0000ffffu, 0, stack_136);

    return base;
}
