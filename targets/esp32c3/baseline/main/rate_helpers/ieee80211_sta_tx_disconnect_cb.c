/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/wifi_defs.h"

extern uint8_t s_disconnect_evt_pending;
extern uint8_t s_pending_disconnect_evt[sizeof(struct wifi_event_sta_disconnected)];
extern void wifi_event_post(uint32_t, void *, uint32_t);

void ieee80211_sta_tx_disconnect_cb(void)
{
    if (s_disconnect_evt_pending != 0) {
        wifi_event_post(NET80211_WIFI_EVENT_STA_DISCONNECTED,
                        s_pending_disconnect_evt,
                        sizeof s_pending_disconnect_evt);
        s_disconnect_evt_pending = 0;
    }
}
