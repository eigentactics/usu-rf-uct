/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern uint8_t g_mac_sleep_en;
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_reset_mac(void);
extern void ic_mac_init(void);
extern void chm_init(void *);
extern void ic_set_interrupt_handler(void);
extern void chip_enable(void);
extern void pm_noise_check_enable(void);
extern void pm_mac_wakeup(void);
extern void pm_disconnected_start(void);
/* The machine-code call explicitly passes zero in a0. */
extern void set_hmac_stop_arg(uint32_t) __asm__("ieee80211_set_hmac_stop");

void wifi_hw_start(uint32_t vif)
{
    const uint8_t mask = (uint8_t)(UINT32_C(1) << (vif & 31u));
    const uint8_t started = g_ic.hw_vif_mask;
    if (started & mask) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_ioctl.c", 2753);
        for (;;) {}
    }
    const uint8_t active = g_ic.rf_phy_mask;
    if (active & mask) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_ioctl.c", 2754);
        for (;;) {}
    }
    if (started == 0) {
        set_hmac_stop_arg(0);
        g_osi_funcs_p->_wifi_pm_sleep_lock_acquire();
        g_osi_funcs_p->_wifi_clock_enable();
        if (g_mac_sleep_en != 0)
            g_osi_funcs_p->_wifi_rtc_disable_iso();
        g_osi_funcs_p->_phy_enable();
        g_osi_funcs_p->_coex_enable();
        wifi_reset_mac();
        ic_mac_init();
        chm_init(&g_ic);
        ic_set_interrupt_handler();
        chip_enable();
        pm_noise_check_enable();
    } else if (active == 0) {
        g_osi_funcs_p->_wifi_pm_sleep_lock_acquire();
        g_osi_funcs_p->_wifi_clock_enable();
        if (g_mac_sleep_en != 0)
            pm_mac_wakeup();
        if (g_osi_funcs_p->_env_is_chip())
            g_osi_funcs_p->_phy_enable();
        ic_mac_init();
    }
    g_ic.hw_vif_mask |= mask;
    g_ic.rf_phy_mask |= mask;
    if (vif == 0)
        pm_disconnected_start();
}
