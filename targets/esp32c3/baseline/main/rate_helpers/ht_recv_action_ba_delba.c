/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_tx_stop(struct net80211_node *, uint8_t);
extern void ampdu_rx_stop(struct net80211_node *, uint8_t);

int ht_recv_action_ba_delba(struct net80211_node *ni, const uint8_t *arg1,
                            const uint8_t *frm, const uint8_t *arg3)
{
    (void)arg1;
    (void)arg3;

    if (ni == 0) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_ht.c", 3200u);
        for (;;) {
        }
    }

    unsigned reason = ((unsigned)frm[5] << 8) | (unsigned)frm[4];
    unsigned params = ((unsigned)frm[3] << 8) | (unsigned)frm[2];
    unsigned tid = params >> 12;
    unsigned initiator = (params >> 11) & 1u;

    wifi_log(1u, 1024u, 3u,
             "[ADDBA]RX DELBA, reason:%d, delete tid:%d, initiator:%d(%s)",
             reason, tid, initiator, initiator ? "originator" : "recipient");

    if (initiator)
        ampdu_rx_stop(ni, (uint8_t)tid);
    else
        ampdu_tx_stop(ni, (uint8_t)tid);

    return 0;
}
