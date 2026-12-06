/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern uint8_t g_mac_sleep_en;
extern void wifi_log(int, int, int, const char *, ...);
extern void ic_mac_deinit(void);
extern void pm_mac_sleep(void);

void wifi_rf_phy_disable(uint32_t reason)
{
    const uint32_t bit = UINT32_C(1) << (reason & UINT32_C(31));
    uint8_t flags = g_ic.rf_phy_mask;

    if ((flags & bit) == 0) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_ioctl.c", 2729);
        for (;;) {
        }
    }

    flags = (uint8_t)(flags & ~bit);
    g_ic.rf_phy_mask = flags;
    if (flags != 0)
        return;

    ic_mac_deinit();

    if (g_osi_funcs_p->_env_is_chip())
        g_osi_funcs_p->_phy_disable();

    if (g_mac_sleep_en != 0)
        pm_mac_sleep();

    g_osi_funcs_p->_wifi_clock_disable();
    g_osi_funcs_p->_wifi_pm_sleep_lock_release();
}
