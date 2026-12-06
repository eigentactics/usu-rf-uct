/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"
#include "pp/mac_regs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void ieee80211_sta_new_state(struct ieee80211com *, int, int);

void cnx_handshake_timeout_process(void)
{
    uint32_t mac_timer = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    wifi_log(1, 4, 4, "handshake timeout t=%x", mac_timer);

    if (g_ic.wpa2_ent_state == WPA2_ENT_EAP_STATE_IN_PROGRESS) {
        g_ic.wpa2_ent_state = WPA2_ENT_EAP_STATE_NOT_START;

        const struct wpa2_funcs *wpa2 = g_ic.wpa2_cb;
        if (wpa2 != NULL && wpa2->wpa2_deinit != NULL)
            wpa2->wpa2_deinit();
    }

    ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, 0xcc00);
}
