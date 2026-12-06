/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

const uint8_t *ieee80211_find_elem_match(uint8_t id, const uint8_t *elements,
                                        int remaining, const uint8_t *match,
                                        int match_len, int match_offset)
{
    const uint8_t *p = elements;
    const int match_end = (int)((unsigned int)match_offset +
                                (unsigned int)match_len);

    while (remaining > 1) {
        const int payload_len = p[1];
        const int elem_len = payload_len + 2;

        if (elem_len > remaining)
            break;

        const uint8_t *payload = p + 2;
        if (p[0] == id && payload_len >= match_end &&
            memcmp(payload + match_offset, match, (size_t)match_len) == 0)
            return p;

        p = payload + payload_len;
        remaining -= elem_len;
    }

    return NULL;
}
