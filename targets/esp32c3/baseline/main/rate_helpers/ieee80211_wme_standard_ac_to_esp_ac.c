/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

uint8_t ieee80211_wme_standard_ac_to_esp_ac(uint8_t ac)
{
    static const uint8_t ac_map[4] = {2, 3, 1, 0};

    if (ac < 4)
        return ac_map[ac];

    wifi_log(1u, 32u, 1u, "invalid ac=%d", (unsigned)ac);
    return ac;
}
