/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"

extern int chm_is_at_home_channel(void);
extern int ppTxPkt(void *, uint32_t);

int ieee80211_output_pending_eb(void)
{
    struct net80211_ebuf *packet = g_ic.pending_tx_head;
    if (packet == NULL)
        return 0;

    while (chm_is_at_home_channel() != 0) {
        packet = g_ic.pending_tx_head;
        if (packet == NULL)
            break;

        struct net80211_ebuf *next = packet->next;
        g_ic.pending_tx_head = next;
        if (next == NULL)
            g_ic.pending_tx_tail = &g_ic.pending_tx_head;

        packet->next = NULL;
        (void)ppTxPkt(packet, 1);
    }

    return 0;
}
