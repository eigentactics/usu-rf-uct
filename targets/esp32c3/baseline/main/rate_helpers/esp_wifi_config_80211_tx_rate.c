/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *g_wifi_nvs;
extern int wifi_init_completed(void);
extern void wifi_log(int, int, int, const char *, ...);
extern int ic_set_80211_tx_rate(uint8_t, uint32_t);

int esp_wifi_config_80211_tx_rate(uint32_t interface, uint32_t rate)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (interface > 1u) {
        wifi_log(1, 3, 2, "invalid interface");
        return -1;
    }

    if (rate > 42u) {
        wifi_log(1, 3, 2, "invalid rate");
        return -1;
    }

    if (rate >= 41u &&
        g_wifi_nvs[interface == 0u ? 1185u : 1341u] == 0u) {
        wifi_log(1, 3, 2, "invalid rate, need change phy mode to LR");
        return -1;
    }

    (void)ic_set_80211_tx_rate((uint8_t)interface, rate);
    return 0;
}
