/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"
#include "net80211/funcs.h"

extern int offchan_in_progress(void);
extern void chm_cancel_op(uint8_t);
extern int scan_cancel(void);
extern void wifi_destroy_sta(void);
extern int pm_wake_up(void);
extern void ic_set_vif(int, int, const void *, int, int, uint8_t);
extern int wifi_txq_empty(void);
extern void wifi_hw_stop(int);
extern void adc2_wifi_release(void);
extern void wifi_log(int, int, int, const char *, ...);
/* Use the call-site ABI observed in this archive member. */
extern void set_hmac_stop_abi(uint8_t) __asm__("ieee80211_set_hmac_stop");
extern int do_wifi_stop_abi(uint8_t) __asm__("_do_wifi_stop");

int wifi_stop_process(void *arg)
{
    volatile struct ieee80211com *const ic = &g_ic;
    switch (((const uint8_t *)arg)[8]) {
    case 0: {
        if (ic->init_state <= 1)
            return ESP_ERR_WIFI_NOT_STARTED;
        int offchan = offchan_in_progress();
        if (offchan != 0)
            chm_cancel_op((uint8_t)offchan);
        scan_cancel();
        set_hmac_stop_abi(1);
        int result = do_wifi_stop_abi(3);
        wifi_destroy_sta();
        void (*callback)(void) =
            (void (*)(void))net80211_funcs->wifi_destroy_softap;
        if (callback != 0)
            callback();
        pm_wake_up();
        uint8_t promiscuous = ic->promiscuous;
        ic->init_state = 1;
        if (promiscuous == 1)
            ic_set_vif(3, 1, 0, 3, 0, ic->espnow_init_flag);
        return result;
    }
    case 1:
        if (wifi_txq_empty() == 0)
            return -1;
        set_hmac_stop_abi(1);
        return 0;
    case 2: {
        uint8_t mode = ((const volatile struct wifi_nvs *)g_wifi_nvs)->opmode;
        if (ic->promiscuous == 1) {
            /* Drop the promiscuous VIF (bit 2) from the hardware masks. */
            uint8_t flags = ic->hw_vif_mask;
            ic->promiscuous = 0;
            ic->hw_vif_mask = (uint8_t)(flags & 0xfbu);
            ic->rf_phy_mask = (uint8_t)(ic->rf_phy_mask & 0xfbu);
        }
        switch (mode) {
        case 0: /* WIFI_MODE_NULL */
            wifi_hw_stop(3);
            break;
        case 1: /* WIFI_MODE_STA */
            wifi_hw_stop(0);
            break;
        case 2: /* WIFI_MODE_AP */
            wifi_hw_stop(1);
            break;
        case 3: /* WIFI_MODE_APSTA */
            wifi_hw_stop(0);
            wifi_hw_stop(1);
            break;
        }
        adc2_wifi_release();
        return 0;
    }
    default:
        wifi_log(1, 2, 1, "wifi stop stage error, stage=%d\n", (int)((const uint8_t *)arg)[8]);
        return -1;
    }
}
