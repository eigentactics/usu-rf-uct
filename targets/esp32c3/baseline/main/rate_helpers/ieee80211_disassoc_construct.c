/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/node.h"
#include "net80211/output.h"

extern struct net80211_ebuf *ieee80211_get_robustmgtframe(
    uint8_t **, uint32_t, uint32_t, struct net80211_node *);
extern void wifi_log(int, int, int, const char *, ...);

struct net80211_ebuf *ieee80211_disassoc_construct(struct net80211_node *node,
                                                   uint16_t reason)
{
    uint8_t *body;
    struct net80211_ebuf *frame = ieee80211_get_robustmgtframe(
        &body, sizeof(struct net80211_frame), sizeof(reason), node);

    if (frame == NULL) {
        wifi_log(1, 64, 2, "m f disassoc\n");
        return NULL;
    }

    if (node->pmf_enabled != 0) {
        uint8_t *descriptor;
        uint32_t flags;

        memcpy(&descriptor, (uint8_t *)frame +
                            offsetof(struct net80211_ebuf, txdesc),
               sizeof descriptor);
        memcpy(&flags, descriptor, sizeof flags);
        flags |= NET80211_TXDESC_ENCRYPT;   /* protected disassociation (PMF) */
        memcpy(descriptor, &flags, sizeof flags);
    }

    const uint16_t header_length = sizeof(struct net80211_frame);
    const uint16_t body_length = sizeof(reason);

    memcpy((uint8_t *)frame + offsetof(struct net80211_ebuf, hdr_len),
           &header_length, sizeof header_length);
    memcpy(body, &reason, sizeof reason);
    memcpy((uint8_t *)frame + offsetof(struct net80211_ebuf, len),
           &body_length, sizeof body_length);

    return frame;
}
