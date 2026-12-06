/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t rom2_get_tx_gain_value1(uint32_t value,
                                uint32_t byte_out,
                                uint32_t halfword_out,
                                uint32_t difference_out,
                                uint32_t byte_table,
                                uint32_t halfword_table,
                                uint32_t threshold_table,
                                uint32_t count)
{
    uint32_t position = 0;
    uint32_t index;

    for (;;) {
        index = position & UINT32_C(0xff);
        if (index >= count) {
            index = (count - 1u) & UINT32_C(0xff);
            break;
        }

        uint32_t address = threshold_table + 2u * position;
        uint32_t threshold =
            *(const volatile alias_u16 *)(uintptr_t)address;
        ++position;

        /* Sign-extend the threshold, then bias both signed operands. */
        threshold = (threshold ^ UINT32_C(0x8000)) - UINT32_C(0x8000);
        if ((value ^ UINT32_C(0x80000000)) >=
            (threshold ^ UINT32_C(0x80000000)))
            break;
    }

    uint8_t byte = *(const volatile uint8_t *)(uintptr_t)(byte_table + index);
    uint32_t offset = 2u * index;
    *(volatile uint8_t *)(uintptr_t)byte_out = byte;

    uint16_t halfword =
        *(const volatile alias_u16 *)(uintptr_t)(halfword_table + offset);
    *(volatile alias_u16 *)(uintptr_t)halfword_out = halfword;

    uint16_t threshold =
        *(const volatile alias_u16 *)(uintptr_t)(threshold_table + offset);
    *(volatile alias_u16 *)(uintptr_t)difference_out =
        (uint16_t)(value - threshold);

    return value;
}
