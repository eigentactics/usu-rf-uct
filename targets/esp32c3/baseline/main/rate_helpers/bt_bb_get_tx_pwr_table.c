/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint32_t btbb_power_arr[4];

void bt_bb_get_tx_pwr_table(uint32_t *out);

typedef int32_t (*phy_power_fn)(int32_t, int32_t, int32_t);

/* The public prototype is void, but the original leaves the table base in a0. */
uint32_t *bt_bb_get_tx_pwr_table_impl(uint32_t *out)
    __asm__("bt_bb_get_tx_pwr_table");

uint32_t *bt_bb_get_tx_pwr_table_impl(uint32_t *out)
{
    unsigned char *dst = (unsigned char *)&btbb_power_arr;

    *(unsigned char *)out = 16;

    for (int32_t power = -24; power < 24; power += 3) {
        phy_power_fn convert = (phy_power_fn)g_phyFuns[10];
        *dst++ = (unsigned char)convert(power, 20, -24);
    }

    return btbb_power_arr;
}
