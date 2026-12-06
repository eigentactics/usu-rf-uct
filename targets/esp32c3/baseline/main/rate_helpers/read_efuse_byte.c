/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The supplied one-argument prototype does not match the disassembly.
 * The machine code consumes a0 through a3, so callers must supply all
 * four arguments. A call through the one-argument prototype does not
 * specify the byte index or bit range.
 */
uint32_t read_efuse_byte(uint32_t block, uint32_t byte_index,
                         uint32_t high_bit, uint32_t low_bit)
{
    uint32_t block_offset = block == 1u ? 0x44u :
                            block == 2u ? 0x5cu : 0u;
    uint32_t word_index = byte_index >> 2;
    uint32_t word = 0;

    if (word_index <= 6u || word_index == 70u) {
        uint32_t register_offset = word_index == 70u ? 0x1cu :
                                   word_index * 4u;
        uintptr_t address = UINT32_C(0x60008800) + block_offset +
                            register_offset;
        word = *(const volatile uint32_t *)address;
    }

    uint32_t byte = (word >> ((byte_index & 3u) * 8u)) & 0xffu;
    uint32_t span = high_bit - low_bit;

    /* The original unsigned loop never exits when its counter wraps. */
    if (span == UINT32_MAX) {
        for (;;) {
        }
    }

    uint32_t mask = span >= 31u ? UINT32_MAX :
                    (UINT32_C(1) << (span + 1u)) - 1u;
    return (byte >> (low_bit & 31u)) & mask;
}
