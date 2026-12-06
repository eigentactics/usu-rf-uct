/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

#define FREQ_REG(offset) \
    (*(volatile uint32_t *)(uintptr_t)(UINT32_C(DR_REG_RTC_I2C_BASE) + (offset)))

static inline uint32_t load_byte(uint32_t base, uint32_t index)
{
    return *(const volatile uint8_t *)(uintptr_t)(base + index);
}

static inline void write_field(uint32_t offset, uint32_t mask,
                               uint32_t shift, uint32_t value)
{
    uint32_t old = FREQ_REG(offset);
    FREQ_REG(offset) = (old & ~(mask << shift)) | (value << shift);
}

static inline void write_selected_byte(uint32_t selector,
                                       uint32_t data, uint32_t index)
{
    static const uint16_t offsets[4] = {0x0c8, 0x0cc, 0x114, 0x118};
    uint32_t group = selector >> 2;

    if (group < 4u) {
        uint32_t offset = offsets[group];
        uint32_t shift = (selector & 3u) * 8u;
        uint32_t old = FREQ_REG(offset);
        uint32_t value = load_byte(data, index);

        FREQ_REG(offset) = (old & ~(UINT32_C(0xff) << shift))
                         | (value << shift);
    }
}

uint32_t freq_i2c_write_set(uint32_t nibbles,
                           uint32_t pair_lo,
                           uint32_t pair_hi,
                           uint32_t selector_b,
                           uint32_t data_b,
                           uint32_t selector_a,
                           uint32_t data_a,
                           uint32_t count,
                           uint32_t enables)
{
    /* .L31 case order is inferred from the dispatch and case blocks. */
    static const uint16_t pair_offsets[9] = {
        0x0d8, 0x0dc, 0x0e0, 0x0e4, 0x0e8,
        0x0ec, 0x0f0, 0x0f4, 0x10c
    };
    uint32_t enable_bits = 0;
    uint32_t i;

    write_field(0x0c4, 0x1fu, 10u, count & 0x1fu);

    for (i = 0; (uint8_t)i < count; ++i) {
        if (load_byte(enables, i) == 1u)
            enable_bits += UINT32_C(1) << (i & 31u);
    }
    FREQ_REG(0x164) = enable_bits;

    for (i = 0; (uint8_t)i < count; ++i) {
        uint32_t group = (uint8_t)i >> 3;
        uint32_t offset = group == 0u ? 0x100u :
                          group == 1u ? 0x104u : 0x108u;
        uint32_t value = load_byte(nibbles, i) & 0x0fu;

        write_field(offset, 0x0fu, (i & 7u) * 4u, value);
    }

    for (i = 0; (uint8_t)i < count; ++i) {
        uint32_t hi = load_byte(pair_hi, i);
        uint32_t lo = load_byte(pair_lo, i);
        uint32_t pair = (uint8_t)i >> 1;
        uint32_t offset = pair < 9u ? pair_offsets[pair] : 0x110u;

        write_field(offset, 0xffffu, (i & 1u) * 16u, (hi << 8) | lo);
    }

    for (i = 0; (uint8_t)i < count; ++i) {
        uint32_t bit_shift = i & 31u;
        uint32_t nibble_shift = (i & 7u) * 4u;
        uint32_t group = (uint8_t)i >> 3;
        uint32_t offset_a = group == 0u ? 0x0d0u :
                            group == 1u ? 0x0d4u : 0x124u;
        uint32_t offset_b = group == 0u ? 0x11cu :
                            group == 1u ? 0x120u : 0x124u;
        uint32_t shift_b = group < 2u ? nibble_shift :
                           (nibble_shift + 16u) & 31u;

        write_field(0x128, 1u, bit_shift,
                    (load_byte(selector_a, i) >> 4) & 1u);
        write_field(0x12c, 1u, bit_shift,
                    (load_byte(selector_b, i) >> 4) & 1u);
        write_field(offset_a, 0x0fu, nibble_shift,
                    load_byte(selector_a, i) & 0x0fu);
        write_field(offset_b, 0x0fu, shift_b,
                    load_byte(selector_b, i) & 0x0fu);
    }

    for (i = 0; (uint8_t)i < count; ++i) {
        write_selected_byte(load_byte(selector_a, i), data_a, i);
        write_selected_byte(load_byte(selector_b, i), data_b, i);
    }

    return i;
}
