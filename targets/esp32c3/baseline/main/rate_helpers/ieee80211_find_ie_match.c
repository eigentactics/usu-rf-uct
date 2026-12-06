/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <limits.h>
#include <stdint.h>

extern const uint8_t *ieee80211_find_elem_match(
    uint8_t, const uint8_t *, int, const uint8_t *, int, int);

const uint8_t *ieee80211_find_ie_match(
    uint8_t id, const uint8_t *ies, int len,
    const uint8_t *match, int match_len, int match_offset)
{
    if (match_offset != 0) {
        /* Preserve RV32 wraparound without signed overflow. */
        if (match_offset < INT_MIN + 2)
            match_offset = INT_MAX - ((INT_MIN + 1) - match_offset);
        else
            match_offset -= 2;
    }

    return ieee80211_find_elem_match(id, ies, len, match, match_len,
                                     match_offset);
}
