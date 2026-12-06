/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern int adc2_wifi_acquire(void);
extern void ieee80211_set_hmac_stop(int);
extern void wifi_hw_start(int);
extern int wifi_mode_set(uint8_t);
extern int _do_wifi_start(uint8_t);
extern void ieee80211_update_phy_country(void);

int wifi_start_process(void *arg)
{
    (void)arg;
    if (g_ic.init_state > 1) /* already started */
        return 0;
    int result = adc2_wifi_acquire();
    if (result != 0)
        return result;
    ieee80211_set_hmac_stop(result);
    uint8_t mode = g_wifi_nvs->opmode;
    switch (mode) { /* wifi_mode_t */
    case 0: /* WIFI_MODE_NULL */
        wifi_hw_start(3);
        break;
    case 1: /* WIFI_MODE_STA */
        wifi_hw_start(0);
        break;
    case 2: /* WIFI_MODE_AP */
        wifi_hw_start(1);
        break;
    case 3: /* WIFI_MODE_APSTA */
        wifi_hw_start(0);
        wifi_hw_start(1);
        break;
    }
    result = wifi_mode_set(mode);
    if (result != 0)
        return result;
    result = _do_wifi_start(mode);
    if (result != 0)
        return result;
    g_ic.init_state = 2;
    ieee80211_update_phy_country();
    return 0;
}
