/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/action.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern struct net80211_ebuf *ieee80211_get_robustmgtframe(
    uint8_t **, uint32_t, uint32_t, uint8_t *);
extern void ieee80211_set_tx_desc(uint8_t *, struct net80211_ebuf *, uint32_t,
                                  uint32_t, uint32_t);
extern int ieee80211_mgmt_output(uint8_t *, struct net80211_ebuf *, uint32_t);

int ieee80211_send_sa_query(uint8_t *node, uint8_t action, uint16_t transaction_id)
{
    uint8_t *body;
    struct net80211_ebuf *frame =
        ieee80211_get_robustmgtframe(&body, sizeof(struct net80211_frame),
                                     sizeof(struct net80211_sa_query_body),
                                     node);

    if (frame == NULL) {
        wifi_log(1, 64, 1, "Mem alloc fail for SA Query");
        return 1;
    }

    uint8_t *metadata;
    uint32_t flags;
    memcpy(&metadata, (uint8_t *)frame +
                      offsetof(struct net80211_ebuf, txdesc), sizeof metadata);
    memcpy(&flags, metadata, sizeof flags);
    flags |= UINT32_C(1);
    memcpy(metadata, &flags, sizeof flags);

    const uint16_t header_len = sizeof(struct net80211_frame);
    memcpy((uint8_t *)frame + offsetof(struct net80211_ebuf, hdr_len),
           &header_len, sizeof header_len);

    uint8_t *payload = body;
    const size_t id_offset =
        offsetof(struct net80211_sa_query_body, transaction_id);
    payload[id_offset] = (uint8_t)transaction_id;
    payload[offsetof(struct net80211_sa_query_body, category)] =
        IEEE80211_ACTION_CAT_SA_QUERY;
    payload[id_offset + 1] = (uint8_t)(transaction_id >> 8);
    payload[offsetof(struct net80211_sa_query_body, action)] = action;

    const uint16_t body_len = sizeof(struct net80211_sa_query_body);
    memcpy((uint8_t *)frame + offsetof(struct net80211_ebuf, len),
           &body_len, sizeof body_len);

    ieee80211_set_tx_desc(node, frame, 7, 0, 0);
    int result = ieee80211_mgmt_output(node, frame,
                                       IEEE80211_FC0_SUBTYPE_ACTION);

    if (result == 0) {
        /* The retail code reads the transaction ID back after output. */
        unsigned high = body[id_offset + 1];
        unsigned low = body[id_offset];
        wifi_log(1, 64, 3, "Send SA Query %s with transaction id %x",
                 action == IEEE80211_ACTION_SA_QUERY_REQUEST ? "req" : "resp",
                 (high << 8) | low);
    }

    return result;
}
