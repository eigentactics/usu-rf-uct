/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *ieee80211_find_elem_match(uint8_t, const uint8_t *,
                                                int, const uint8_t *, int, int);

const uint8_t *ieee80211_find_ext_elem(uint8_t ext_id, const uint8_t *elems,
                                      int len)
{
    uint8_t match = ext_id;
    return ieee80211_find_elem_match(255, elems, len, &match, 1, 0);
}
