/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern int wifi_init_completed(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void ic_set_bar_rate(uint8_t);
extern void ic_trc_update_def_rate(uint32_t, uint32_t, uint8_t);

int esp_wifi_config_11b_rate(uint32_t iface, uint8_t enable)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (g_ic.init_state > 1u) {
        wifi_log(1, 3, 2, "should be called before wifi start");
        return -1;
    }

    if (iface > 1u) {
        wifi_log(1, 3, 2, "invalid interface");
        return -1;
    }

    const uint8_t mask = (iface == 0u) ? 0x10u : 0x20u;

    if (enable != 0u) {
        wifi_log(1, 3, 3, iface == 0u
                 ? "disable sta 11b rate"
                 : "disable ap 11b rate");
        g_ic.no_11b_rate |= mask;
    } else {
        wifi_log(1, 3, 3, iface == 0u
                 ? "enable sta 11b rate"
                 : "enable ap 11b rate");
        g_ic.no_11b_rate &= (uint8_t)~mask;
    }

    ic_set_bar_rate(enable);
    ic_trc_update_def_rate(1u, iface, enable);
    return 0;
}
