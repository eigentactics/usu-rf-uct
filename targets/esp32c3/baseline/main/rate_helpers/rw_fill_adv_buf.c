/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ADV_payload[24];

typedef uint32_t alias_word_t __attribute__((__may_alias__));

uint32_t rw_fill_adv_buf(uint32_t address)
{
    for (uint32_t offset = 0; offset < 24; offset += 4) {
        uint32_t word =
            *(const volatile alias_word_t *)(const void *)(ADV_payload + offset);
        *(volatile alias_word_t *)(uintptr_t)(address + offset) = word;
    }

    return address;
}
