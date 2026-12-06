/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t PRBS9[1028];

typedef uint32_t word32 __attribute__((__may_alias__));

uint32_t rw_bt_v9_rx_prbs9_status(uint32_t descriptor,
                                  uint32_t bit_count_out,
                                  uint32_t error_count_out)
{
    uint32_t length_field =
        *(const volatile word32 *)(uintptr_t)(descriptor + 4u);
    uint32_t address_field =
        *(const volatile word32 *)(uintptr_t)(descriptor + 8u);
    uint32_t length = (length_field >> 19) & 1023u;
    uint32_t last_word = length >> 2;
    uint32_t tail_mask = (UINT32_C(1) << (8u * (length & 3u))) - 1u;
    uint32_t rx_address = UINT32_C(0x3fcd0000) + (address_field >> 16);
    volatile word32 *errors = (volatile word32 *)(uintptr_t)error_count_out;
    uint32_t i = 0;

    *errors = 0;
    do {
        uint32_t received =
            *(const volatile word32 *)(uintptr_t)(rx_address + 4u * i);
        uint32_t expected = *(const volatile word32 *)(PRBS9 + 4u * i);
        uint32_t diff = received ^ expected;

        if (i == last_word)
            diff &= tail_mask;

        uint32_t count = *errors;
        for (uint32_t bit = 0; bit < 32u; ++bit)
            count += (diff >> bit) & 1u;
        *errors = count;
    } while (++i <= last_word);

    *(volatile word32 *)(uintptr_t)bit_count_out = length << 3;
    return i;
}
