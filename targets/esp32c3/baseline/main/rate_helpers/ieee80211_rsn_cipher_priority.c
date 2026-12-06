/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

uint32_t ieee80211_rsn_cipher_priority(uint32_t cipher)
{
    static const uint32_t source[6] = {12, 3, 11, 1, 0, 32};
    uint32_t table[6];

    /* Preserve the external memcpy call even when builtins are enabled. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(table, source, sizeof table);

    for (uint32_t i = 0; i < 6; ++i) {
        if (table[i] == cipher)
            return i;
    }

    return 6;
}
