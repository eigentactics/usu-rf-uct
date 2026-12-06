/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t maxSecretKey_256[];

uint32_t r_isValidSecretKey_256(uint32_t key_addr)
{
    const volatile uint8_t *key =
        (const volatile uint8_t *)(uintptr_t)key_addr;
    const volatile uint8_t *max_key = maxSecretKey_256;

    int i;
    for (i = 31; i >= 0; --i) {
        if (key[i] != 0)
            break;
    }

    if (i < 0 && key[0] == 0)
        return 0;

    for (i = 31; i >= 0; --i) {
        uint8_t byte = key[i];
        uint8_t limit = max_key[i];

        if (byte > limit)
            return 0;
        if (byte < limit)
            return 1;
    }

    return 1;
}
