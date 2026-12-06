/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ebuf.h"
#include "net80211/ic.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ic_tx_pkt(struct net80211_ebuf *);
extern void ic_ebuf_recycle_tx(struct net80211_ebuf *);

/*
 * Drain the frames queued while the radio was off channel
 * (g_ic.pending_tx_head): transmit them, or recycle them when transmit is 0.
 */
void scan_flush_all_tx_buf(uint32_t transmit)
{
    for (;;) {
        struct net80211_ebuf *packet = g_ic.pending_tx_head;
        if (packet == NULL)
            return;

        wifi_log(1, 8, 5, "send eb=%p at home", (void *)packet);

        /* Reload the queue head after logging, but process the saved packet. */
        struct net80211_ebuf *next = g_ic.pending_tx_head->next;
        g_ic.pending_tx_head = next;
        if (next == NULL)
            g_ic.pending_tx_tail = &g_ic.pending_tx_head;

        packet->next = NULL;
        if (transmit != 0) {
            ic_tx_pkt(packet);
        } else {
            wifi_log(1, 64, 3, "clear tx_buf");
            ic_ebuf_recycle_tx(packet);
        }
    }
}
