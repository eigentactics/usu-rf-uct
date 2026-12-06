/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ic.h"

extern void wifi_hw_start(int);
extern void wifi_hw_stop(int);
extern void ic_set_vif(int, int, const void *, int, int, uint8_t);

int wifi_set_promis_process(void *arg)
{
    const uint8_t enable = ((const uint8_t *)arg)[8];
    const uint8_t state = g_ic.promiscuous;
    if (enable != 0) {
        if (state != 1) {
            _Alignas(4) uint8_t broadcast_mac[6] = {
                0xff, 0xff, 0xff, 0xff, 0xff, 0xff
            };
            wifi_hw_start(2);
            ic_set_vif(3, 0, broadcast_mac, 3, 0, g_ic.espnow_init_flag);
            g_ic.promiscuous = 1;
        }
    } else if (state != 0) {
        ic_set_vif(3, 1, NULL, 3, 0, g_ic.espnow_init_flag);
        g_ic.promiscuous = 0;
        wifi_hw_stop(2);
    }
    return 0;
}
