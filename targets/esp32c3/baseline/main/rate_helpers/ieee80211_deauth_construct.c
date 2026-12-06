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

struct net80211_ebuf *ieee80211_deauth_construct(struct net80211_node *node,
                                                 uint16_t reason)
{
    uint8_t *body;
    struct net80211_ebuf *frame = ieee80211_get_robustmgtframe(
        &body, sizeof(struct net80211_frame), sizeof(reason), node);

    if (frame == NULL) {
        wifi_log(1, 64, 2, "m f deauth reason:%d\n", (int)reason);
        return NULL;
    }

    if (node->pmf_enabled != 0) {
        void *desc;
        uint32_t flags;

        memcpy(&desc, (uint8_t *)frame +
                      offsetof(struct net80211_ebuf, txdesc), sizeof(desc));
        memcpy(&flags, desc, sizeof(flags));
        flags |= NET80211_TXDESC_ENCRYPT;   /* protected deauthentication (PMF) */
        memcpy(desc, &flags, sizeof(flags));
    }

    const uint16_t header_len = sizeof(struct net80211_frame);
    const uint16_t body_len = sizeof(reason);

    memcpy((uint8_t *)frame + offsetof(struct net80211_ebuf, hdr_len),
           &header_len, sizeof(header_len));
    memcpy(body, &reason, sizeof(reason));
    memcpy((uint8_t *)frame + offsetof(struct net80211_ebuf, len),
           &body_len, sizeof(body_len));

    return frame;
}
