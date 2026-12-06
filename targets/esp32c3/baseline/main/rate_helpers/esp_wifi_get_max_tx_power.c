/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ic.h"

extern uint8_t wifi_get_max_tx_power_ic[] __asm__("g_ic");
extern int wifi_init_completed(void);
extern int8_t phy_get_most_tpw(void);

int esp_wifi_get_max_tx_power(int8_t *power)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (wifi_get_max_tx_power_ic[
            offsetof(struct ieee80211com, init_state)] <= 1)
        return 0x3002;

    if (power == 0)
        return 0x102;

    *power = phy_get_most_tpw();
    return 0;
}
