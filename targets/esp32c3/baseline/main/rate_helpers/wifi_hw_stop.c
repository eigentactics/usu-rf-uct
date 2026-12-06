/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"

extern uint8_t g_mac_sleep_en;
extern void wifi_log(int, int, int, const char *, ...);
extern void ieee80211_set_hmac_stop(int);
extern void pm_noise_check_disable(void);
extern int wifi_stop_sw_txq(void);
extern void ic_stop_hw_txq(void);
extern void chip_disable(void);
extern void chm_deinit(void);
extern void ic_mac_deinit(void);
extern void ic_clear_interrupt_handler(void);
extern void pm_mac_sleep(void);
extern void pm_disconnected_stop(void);

void wifi_hw_stop(uint32_t vif)
{
    volatile struct ieee80211com *const ic = &g_ic;
    const uint32_t bit = UINT32_C(1) << (vif & 31u);
    uint8_t started = ic->hw_vif_mask;
    if ((started & bit) == 0) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_ioctl.c", 0xb08);
        for (;;) {}
    }
    uint8_t active = ic->rf_phy_mask;
    if ((active & bit) == 0) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_ioctl.c", 0xb0d);
        for (;;) {}
    }
    started = (uint8_t)(started & ~bit);
    active = (uint8_t)(active & ~bit);
    ic->hw_vif_mask = started;
    ic->rf_phy_mask = active;
    if (started == 0) {
        ieee80211_set_hmac_stop(1);
        pm_noise_check_disable();
        (void)wifi_stop_sw_txq();
        ic_stop_hw_txq();
        chip_disable();
        chm_deinit();
        ic_mac_deinit();
        ic_clear_interrupt_handler();
        g_osi_funcs_p->_coex_disable();
        g_osi_funcs_p->_phy_disable();
        if (g_mac_sleep_en != 0)
            g_osi_funcs_p->_wifi_rtc_enable_iso();
    } else if (active == 0) {
        ic_mac_deinit();
        if (g_osi_funcs_p->_env_is_chip())
            g_osi_funcs_p->_phy_disable();
        if (g_mac_sleep_en != 0)
            pm_mac_sleep();
    }
    if (started == 0 || active == 0) {
        g_osi_funcs_p->_wifi_clock_disable();
        g_osi_funcs_p->_wifi_pm_sleep_lock_release();
    }
    if (vif == 0)
        pm_disconnected_stop();
}
