/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t ieee80211_vnd_ie_size_part0(uint32_t)
    __asm__("ieee80211_vnd_ie_size.part.0");

uint16_t ieee80211_vnd_ie_size(uint32_t type)
{
    if (type > 5u)
        return 0;

    return ieee80211_vnd_ie_size_part0(type);
}
