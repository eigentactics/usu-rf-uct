/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t SCAN_RSP_payload[20];

typedef uint32_t alias_word_t __attribute__((__may_alias__));

uint32_t rw_fill_scanrsp_buf(uint32_t address)
{
    for (uint32_t offset = 0; offset < 20; offset += 4) {
        const volatile alias_word_t *src =
            (const volatile alias_word_t *)(SCAN_RSP_payload + offset);
        volatile alias_word_t *dst =
            (volatile alias_word_t *)(uintptr_t)(address + offset);

        uint32_t word = *src;
        *dst = word;
    }

    return address;
}
