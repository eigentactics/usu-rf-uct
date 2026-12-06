/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int ieee80211_iserp_rateset(const uint8_t *rates)
{
    static const uint8_t required[] = { 2, 4, 11, 22, 12, 24, 48 };
    const unsigned int count = rates[0];

    if (count < sizeof required)
        return 0;

    for (unsigned int i = 0; i < sizeof required; ++i) {
        const unsigned int target = required[i];
        unsigned int j = 0;

        /* Restart the scan for each required rate, ignoring the basic-rate bit. */
        for (;;) {
            const unsigned int rate = rates[j + 1] & 0x7fu;

            if (rate == target)
                break;
            if (rate > target || ++j == count)
                return 0;
        }
    }

    return 1;
}
