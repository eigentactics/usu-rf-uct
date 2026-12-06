/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

extern uint32_t sta_is_wpa3_enabled(void);
extern void ieee80211_sta_new_state(struct ieee80211com *, uint32_t, uint32_t);

void sta_retry_assoc(void)
{
    struct net80211_vap *sta = net80211_sta_vap();

    if (sta->bss == NULL)
        return;

    g_osi_funcs_p->_timer_disarm(sta->assoc_comeback_timer);
    g_osi_funcs_p->_timer_done(sta->assoc_comeback_timer);

    if (sta_is_wpa3_enabled() != 0 &&
        g_ic.sta_security.dot11_authmode == NET80211_DOT11_AUTH_SAE) {
        const struct wpa_funcs *wpa = g_ic.wpa_cb;
        wpa->wpa_sta_clear_curr_pmksa();
        ieee80211_sta_new_state(&g_ic, NET80211_S_AUTH,
                                IEEE80211_FC0_SUBTYPE_AUTH);
    } else {
        ieee80211_sta_new_state(&g_ic, NET80211_S_ASSOC, 0);
    }
}
