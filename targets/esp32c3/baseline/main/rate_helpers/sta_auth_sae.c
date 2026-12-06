/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

extern uint32_t sta_is_wpa3_enabled(void);
extern void ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void ieee80211_sta_new_state(struct ieee80211com *, uint32_t, uint32_t);
extern void pm_on_coex_schm_status_config(uint32_t);
extern void pm_on_coex_schm_process_restart(void);
extern void cnx_auth_timeout(void);

/* Supplicant result meaning "frame consumed, nothing to send". */
#define SAE_RX_SILENT 0x301bu

void sta_auth_sae(struct net80211_node *ni, uint8_t *frame, uint32_t frame_len,
                  uint32_t sequence, uint32_t status)
{
    struct net80211_vap *vap;
    uint32_t result;

    if (ni == NULL)
        return;

    vap = ni->vap;
    if (vap == NULL || sta_is_wpa3_enabled() == 0)
        return;

    if (status != IEEE80211_STATUS_SUCCESS &&
        status != IEEE80211_STATUS_ANTI_CLOGGING_TOKEN_REQ &&
        (uint16_t)(status - IEEE80211_STATUS_SAE_HASH_TO_ELEMENT) >
            IEEE80211_STATUS_SAE_PK - IEEE80211_STATUS_SAE_HASH_TO_ELEMENT)
        goto failure;

    if ((g_ic.sta_security.dot11_authmode & 253u) != 4u)
        goto failure;

    const struct wpa_funcs *wpa = g_ic.wpa_cb;
    uint32_t (*parse)(uint8_t *, uint32_t, uint32_t, uint32_t) =
        (uint32_t (*)(uint8_t *, uint32_t, uint32_t, uint32_t))(void *)wpa->wpa3_parse_sae_msg;
    result = parse(frame, frame_len, sequence, status);

    if (result == SAE_RX_SILENT)
        return;
    if (result == 0)
        g_ic.sta_security.sae_seq = (uint8_t)sequence;
    else if (result != IEEE80211_STATUS_FINITE_CYCLIC_GROUP_NOT_SUPPORTED)
        goto failure;

    if (sequence == 1) {
        uint32_t argument = 2;

        if (status == IEEE80211_STATUS_ANTI_CLOGGING_TOKEN_REQ ||
            result == IEEE80211_STATUS_FINITE_CYCLIC_GROUP_NOT_SUPPORTED)
            argument = (result << 16) | 1u;

        ieee80211_send_mgmt(ni, 176, argument);
        if (result != 0)
            goto failure;

        pm_on_coex_schm_status_config(2);
        if (g_osi_funcs_p->_coex_status_get() != 0)
            pm_on_coex_schm_process_restart();

        if (status != IEEE80211_STATUS_ANTI_CLOGGING_TOKEN_REQ) {
            g_osi_funcs_p->_timer_disarm(vap->mlme_timer);
            g_osi_funcs_p->_timer_done(vap->mlme_timer);
            g_osi_funcs_p->_timer_setfn(vap->mlme_timer, (void *)cnx_auth_timeout, NULL);
            g_osi_funcs_p->_timer_arm(vap->mlme_timer, 2000, 0);
        }
    } else if (sequence == 2) {
        ieee80211_sta_new_state(&g_ic, NET80211_S_ASSOC, 0);
        g_ic.sta_security.sae_seq = 0;
    }
    return;

failure:
    if (vap->state == NET80211_S_AUTH)
        ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, 1536);
}
