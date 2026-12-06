/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t rx_halfword __attribute__((__may_alias__));
typedef uint32_t rx_word __attribute__((__may_alias__));

static uint32_t rx_expected_word(uint32_t index)
{
    uint32_t offset = index << 2;

    return ((offset + 3u) << 24)
         | (((offset + 2u) & 0xffu) << 16)
         | (((offset + 1u) & 0xffu) << 8)
         | (offset & 0xffu);
}

uint32_t rx_data_check(void *descriptor, void *format)
{
    uintptr_t base = (uintptr_t)descriptor & 0xffffu;
    uint32_t length;

    if ((uintptr_t)format <= 15u)
        length = *(const volatile rx_halfword *)(base + 2u) & 0x0fffu;
    else
        length = (*(const volatile rx_word *)(base + 4u) >> 8) & 0xffffu;

    uintptr_t payload = base + 12u;
    uint32_t limit = (length >> 2) - 1u;
    uint32_t index = 0;

    for (; index < limit; ++index, payload += 4u) {
        volatile rx_word *word = (volatile rx_word *)payload;

        if (*word != rx_expected_word(index))
            return 0;
        *word = 0;
    }

    uint32_t tail = length & 3u;
    if (tail == 0)
        return 1;

    uint32_t mask = (UINT32_C(1) << (tail * 8u)) - 1u;
    uint32_t actual = *(const volatile rx_word *)payload;
    return ((actual ^ rx_expected_word(index)) & mask) == 0;
}
