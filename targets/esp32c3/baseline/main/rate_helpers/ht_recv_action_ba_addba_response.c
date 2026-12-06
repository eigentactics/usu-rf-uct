/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "core/wifi_menuconfig.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void addba_stop_timeout(struct ieee80211_tx_ampdu *);
extern void ic_ampdu_op(uint32_t, uint32_t, uint32_t, uint32_t, uint8_t *);

/* IEEE 802.11 status code 37: the request has been declined. */
#define WLAN_STATUS_REQUEST_DECLINED 37u

int ht_recv_action_ba_addba_response(struct net80211_node *ni,
                                    const uint8_t *arg1, const uint8_t *body,
                                    const uint8_t *arg3)
{
    (void)arg1;
    (void)arg3;

    /* ADDBA Response body: category, action, dialog token, status, BA parameters. */
    unsigned status = (unsigned)body[3] | ((unsigned)body[4] << 8);
    unsigned params = (unsigned)body[5] | ((unsigned)body[6] << 8);
    unsigned token = body[2];
    unsigned tid = (params >> 2) & 15u;

    struct ieee80211_tx_ampdu *tap = ni->tx_ampdu[tid];
    if (tap == NULL) {
        wifi_log(1, 1024, 2, "[ADDBA]RX addba response, tid:%d, ba not setup", tid);
        return 0;
    }

    unsigned flags = tap->txa_flags;
    if ((flags & IEEE80211_AGGR_XCHGPEND) == 0) {
        wifi_log(1, 1024, 2,
                 "[ADDBA]RX addba response, tid:%d, txa_attempts:%d, state wrong txa_flags:0x%x",
                 tid, (unsigned)tap->txa_attempts, flags);
        return 0;
    }

    unsigned expected_token = tap->txa_token;
    if (expected_token != token) {
        wifi_log(1, 1024, 2,
                 "[ADDBA]RX addba response, tid:%d, txa_attempts:%d, token mismatch, expect:%d(rx:%d), status:%d%s",
                 tid, (unsigned)tap->txa_attempts, expected_token, token, status,
                 status == WLAN_STATUS_REQUEST_DECLINED ? "(declined)" : "");
        return 0;
    }

    /* BA policy (parameters bit 1) must match the one we requested. */
    if (((params >> 1) & 1u) != (flags & IEEE80211_AGGR_IMMEDIATE))
        return 0;

    addba_stop_timeout(tap);

    if (status != 0) {
        tap->txa_flags = (uint16_t)(tap->txa_flags | IEEE80211_AGGR_NAK);
        return 0;
    }

    unsigned window = params >> 6;
    if (window == 0 || window > 64u)
        window = 64u;

    int tx_buf_type = g_wifi_menuconfig.tx_buf_type;
    tap->txa_wnd = (uint16_t)window;
    if (tx_buf_type == 0) {
        int32_t static_tx_buf_num = g_wifi_menuconfig.static_tx_buf_num;
        if (static_tx_buf_num > 5 && (unsigned)(static_tx_buf_num / 2) < window)
            tap->txa_wnd = (uint16_t)(static_tx_buf_num / 2);
    }

    uintptr_t vap = (uintptr_t)ni->vap;
    uintptr_t ap_vif = (uintptr_t)g_ic.ap_vif;
    uintptr_t sta_vif = (uintptr_t)g_ic.sta_vif;
    unsigned index = 0;
    if (vap == ap_vif || vap == (uintptr_t)g_ic.aux_vif)
        index = ni->ap_index;

    ic_ampdu_op(vap != sta_vif, index, tid, 1, ni->macaddr);

    flags = tap->txa_flags;
    tap->txa_attempts = 0;
    tap->txa_flags = (uint16_t)(flags | IEEE80211_AGGR_RUNNING);

    unsigned active = ni->tx_ampdu_active | (1u << tid);
    uint32_t node_flags = ni->flags;
    ni->tx_ampdu_active = (uint8_t)active;
    /* Parameters bit 0: A-MSDU in A-MPDU supported. */
    if ((node_flags & IEEE80211_NODE_AMSDU_TX) != 0 && (params & 1u) != 0)
        tap->txa_flags = (uint16_t)(flags | IEEE80211_AGGR_RUNNING |
                                    IEEE80211_AGGR_AMSDU);

    return 0;
}
