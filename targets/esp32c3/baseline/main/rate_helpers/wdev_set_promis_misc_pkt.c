/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern void hal_sniffer_set_promis_misc_pkt(uint32_t, uint32_t);

void wdev_set_promis_misc_pkt(uint32_t enable)
{
    if (enable != 0 && wDevCtrl.promis != 0) {
        uint32_t mask = wDevCtrl.promis_filter;

        if ((mask & WDEV_PROMIS_FILTER_MISC) != 0) {
            hal_sniffer_set_promis_misc_pkt(1, mask);
            return;
        }
    }

    hal_sniffer_set_promis_misc_pkt(0, 0);
}
