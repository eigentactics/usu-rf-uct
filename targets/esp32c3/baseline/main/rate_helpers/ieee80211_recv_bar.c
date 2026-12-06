/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/node.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ieee80211_process_bar_info(struct net80211_node *, uint16_t,
                                       uint16_t);

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

void ieee80211_recv_bar(struct net80211_node *node, struct net80211_ebuf *rx)
{
    const uint8_t *buffer;
    const uint8_t *frame;
    uint16_t sequence;
    uint16_t control;

    if (!node || !rx) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_ht.c", 1958);
        for (;;)
            ;
    }

    memcpy(&buffer, (const uint8_t *)rx +
                    offsetof(struct net80211_ebuf, desc), sizeof buffer);
    memcpy(&frame, buffer + offsetof(struct net80211_lldesc, buf),
           sizeof frame);
    sequence = load_le16(frame +
                         offsetof(struct net80211_bar_frame, seq_ctrl));
    control = load_le16(frame + offsetof(struct net80211_bar_frame, control));
    ieee80211_process_bar_info(node, control, sequence);
}
