/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"

extern void ampdu_tx_stop(struct net80211_node *, uint8_t);
extern int ieee80211_send_action(struct net80211_node *, uint32_t, uint32_t,
                                 void *);

void ieee80211_ampdu_stop(struct net80211_node *ni,
                          struct ieee80211_tx_ampdu *tap, uint16_t reason)
{
    uint16_t flags = tap->txa_flags;

    tap->txa_flags = (uint16_t)(flags & ~0x0020u);

    if ((flags & IEEE80211_AGGR_RUNNING) == 0)
        return;

    const uint8_t tid = tap->txa_tid;
    ampdu_tx_stop(ni, tid);

    /* ht_send_action_ba_delba() arguments: TID, 0x0800, reason code. */
    _Alignas(8) uint16_t action_args[3] = {tid, 0x0800u, reason};
    (void)ieee80211_send_action(ni, 3u, 2u, action_args);
}
