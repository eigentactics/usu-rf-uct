/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern uint8_t g_mac_sleep_en;

extern void wifi_log(int, int, int, const char *, ...);
extern void pm_mac_wakeup(void);
extern void ic_mac_init(void);

void wifi_rf_phy_enable(uint32_t reason)
{
    const uint32_t bit = UINT32_C(1) << (reason & 31u);
    const uint8_t state = g_ic.rf_phy_mask;

    if ((state & bit) != 0u) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_ioctl.c", 2705);
        for (;;) {
        }
    }

    if (state == 0u) {
        g_osi_funcs_p->_wifi_pm_sleep_lock_acquire();
        g_osi_funcs_p->_wifi_clock_enable();

        if (g_mac_sleep_en != 0u)
            pm_mac_wakeup();

        if (g_osi_funcs_p->_env_is_chip())
            g_osi_funcs_p->_phy_enable();

        ic_mac_init();
    }

    g_ic.rf_phy_mask = (uint8_t)(g_ic.rf_phy_mask | bit);
}
