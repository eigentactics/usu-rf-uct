/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static int rate_element_contains(const uint8_t *element, uint8_t rate)
{
    if (element == 0)
        return 0;

    const unsigned int count = element[1];

    for (unsigned int i = 0; i < count; ++i) {
        /* Bit 7 marks a basic rate and is not part of the rate value. */
        if (((element[2 + i] ^ rate) & 0x7f) == 0)
            return 1;
    }

    return 0;
}

int ieee80211_is_support_rate(const uint8_t *rates,
                             const uint8_t *extended_rates,
                             uint8_t rate)
{
    return rate_element_contains(rates, rate) ||
           rate_element_contains(extended_rates, rate);
}
