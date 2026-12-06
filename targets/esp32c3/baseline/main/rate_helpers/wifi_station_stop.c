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
extern uint8_t s_pending_disconnect_evt[sizeof(struct wifi_event_sta_disconnected)];

extern void ftm_initiator_cleanup(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_disconnect_process(uint32_t);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern void ic_set_vif(uint32_t, uint32_t, void *, uint32_t, uint32_t, uint32_t);
extern void hal_disable_sta_tsf(void);
extern void clear_bss_queue(void);

int wifi_station_stop(void)
{
    struct net80211_vap *sta = net80211_sta_vap();

    if (sta == NULL || (sta->started & NET80211_VAP_STA_STARTED) == 0)
        return ESP_OK;

    uint8_t no_11b_rate = g_ic.no_11b_rate;
    ftm_initiator_cleanup();

    wifi_log(1, 4, 4, "connect status %d -> %d",
             (int)net80211_sta_vap()->connect_status, 0);

    net80211_sta_vap()->connect_status = 0;
    sta->started = (uint8_t)(sta->started & ~NET80211_VAP_STA_STARTED);

    wifi_disconnect_process(0);
    if (s_disconnect_evt_pending != 0) {
        wifi_event_post(NET80211_WIFI_EVENT_STA_DISCONNECTED,
                        s_pending_disconnect_evt,
                        sizeof s_pending_disconnect_evt);
        s_disconnect_evt_pending = 0;
    }

    ic_set_vif(0, 1, NULL, 0,
               (no_11b_rate >> NET80211_IC_NO_11B_STA_SHIFT) & 1u,
               g_ic.espnow_init_flag);
    hal_disable_sta_tsf();
    clear_bss_queue();

    const struct wpa_funcs *wpa = g_ic.wpa_cb;
    if (wpa != NULL)
        wpa->wpa_sta_deinit();

    wifi_event_post(NET80211_WIFI_EVENT_STA_STOP, NULL, 0);
    return ESP_OK;
}
