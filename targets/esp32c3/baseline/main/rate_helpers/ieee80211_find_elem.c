/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t *ieee80211_find_elem_match(uint8_t, const uint8_t *, int,
                                               const uint8_t *, int, int);

const uint8_t *ieee80211_find_elem(uint8_t id, const uint8_t *elements, int len)
{
    return ieee80211_find_elem_match(id, elements, len, NULL, 0, 0);
}
