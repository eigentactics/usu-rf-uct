/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int8_t phy_get_most_tpw(void);

int8_t ieee80211_regdomain_max_tx_power(void)
{
    /* Retail keeps this table writable, in .data.s_map (never written). Without the section
       GCC promotes the never-written static to .rodata. */
    static int8_t s_map[12][2] __attribute__((section(".data.s_map"))) = {
        {-4, -1}, { 8,  2}, {20,  5}, {28,  7},
        {34,  8}, {44, 11}, {52, 13}, {56, 14},
        {60, 15}, {66, 16}, {72, 18}, {80, 20}
    };
    const int8_t tpw = phy_get_most_tpw();

    for (unsigned int i = 0; i < sizeof s_map / sizeof s_map[0]; ++i) {
        if (tpw <= s_map[i][0])
            return s_map[i][1];
    }

    return 20;
}
