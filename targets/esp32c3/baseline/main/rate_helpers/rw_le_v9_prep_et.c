/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The supplied six-argument declaration is incomplete: the machine code
 * consumes all eight argument registers and ten additional stack words.
 * Use the full ABI signature for the definition while exporting the
 * requested symbol. A call passing only six arguments is not valid.
 */
uint32_t rw_le_v9_prep_et_impl(
    uint32_t address,
    uint32_t v1,  uint32_t v2,  uint32_t v3,  uint32_t v4,
    uint32_t v5,  uint32_t v6,  uint32_t v7,  uint32_t v8,
    uint32_t v9,  uint32_t v10, uint32_t v11, uint32_t v12,
    uint32_t v13, uint32_t v14, uint32_t v15, uint32_t v16,
    uint32_t v17) __asm__("rw_le_v9_prep_et");

static inline void write_field(volatile uint32_t *word, uint32_t mask,
                               uint32_t bits)
{
    uint32_t old = *word;
    *word = (old & ~mask) | (bits & mask);
}

uint32_t rw_le_v9_prep_et_impl(
    uint32_t address,
    uint32_t v1,  uint32_t v2,  uint32_t v3,  uint32_t v4,
    uint32_t v5,  uint32_t v6,  uint32_t v7,  uint32_t v8,
    uint32_t v9,  uint32_t v10, uint32_t v11, uint32_t v12,
    uint32_t v13, uint32_t v14, uint32_t v15, uint32_t v16,
    uint32_t v17)
{
    volatile uint32_t *p = (volatile uint32_t *)(uintptr_t)address;

    write_field(p + 0, 0x0000f800u, v1 << 11);
    write_field(p + 0, 0x00000400u, v2 << 10);
    write_field(p + 0, 0x00000200u, v3 << 9);
    write_field(p + 0, 0x00000100u, v4 << 8);
    write_field(p + 0, 0x00000080u, v5 << 7);
    write_field(p + 0, 0x00000040u, v6 << 6);
    write_field(p + 0, 0x00000038u, v7 << 3);
    write_field(p + 0, 0x00000007u, v8);
    write_field(p + 0, 0xffff0000u, v9 << 16);

    write_field(p + 1, 0x00000fffu, v9 >> 16);
    write_field(p + 1, 0x03ff0000u, v10 << 16);

    write_field(p + 2, 0x00007fffu, v11);
    write_field(p + 2, 0x80000000u, v12 << 31);
    write_field(p + 2, 0x7fff0000u, v13 << 16);

    write_field(p + 3, 0x00001f00u, v14 << 8);
    write_field(p + 3, 0x0000001fu, v15);
    write_field(p + 3, 0x1f000000u, v16 << 24);
    write_field(p + 3, 0x00030000u, v17 << 16);

    return address;
}
