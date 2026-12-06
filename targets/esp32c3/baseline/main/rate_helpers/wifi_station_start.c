/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

extern uint8_t s_disconnect_evt_pending;

extern void hal_enable_sta_tsf(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ic_set_vif(uint32_t, uint32_t, void *, uint32_t, uint32_t, uint32_t);
extern void wifi_event_post(uint32_t, void *, uint32_t);

int wifi_station_start(void *arg)
{
    struct net80211_vap *sta = net80211_sta_vap();
    if (sta == NULL)
        return ESP_ERR_WIFI_CONN;
    if ((sta->started & NET80211_VAP_STA_STARTED) != 0)
        return ESP_OK;

    const struct wpa_funcs *wpa = g_ic.wpa_cb;
    s_disconnect_evt_pending = 0;
    uint8_t no_11b_rate = g_ic.no_11b_rate;

    if (wpa != NULL) {
        g_ic.scan_ap_list.last = &g_ic.scan_ap_list.first;
        g_ic.scan_ap_list.first = NULL;
        /* Retail passes a zero first argument to the hook. */
        ((void (*)(uint32_t))(void *)wpa->wpa_sta_init)(0);
    }

    hal_enable_sta_tsf();
    wifi_log(1, 1, 3, "enable tsf");

    ic_set_vif(0, 0, arg, 0,
               (no_11b_rate >> NET80211_IC_NO_11B_STA_SHIFT) & 1u,
               g_ic.espnow_init_flag);

    wifi_log(1, 4, 4, "connect status %d -> %d",
             (unsigned)net80211_sta_vap()->connect_status, 0u);

    net80211_sta_vap()->connect_status = 0;
    sta->started |= NET80211_VAP_STA_STARTED;
    wifi_event_post(NET80211_WIFI_EVENT_STA_START, NULL, 0);

    return ESP_OK;
}
