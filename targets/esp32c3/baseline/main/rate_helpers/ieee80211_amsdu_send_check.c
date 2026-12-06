/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ht.h"
#include "net80211/output.h"
#include "pp/esf_buf.h"
#include "pp/pp.h"

extern struct net80211_node *ieee80211_search_node(uint32_t, const uint8_t *,
                                                      uint32_t *);
extern uint32_t ieee80211_classify(struct net80211_node *, struct net80211_ebuf *);

#define TID_UNCLASSIFIED 15u

/* A QoS peer with A-MSDU TX negotiated. */
#define NODE_AMSDU_OK (IEEE80211_NODE_AMSDU_TX | NET80211_NODE_F_QOS)

int ieee80211_amsdu_send_check(struct net80211_ebuf *eb)
{
    uint32_t *meta = eb->ctrl;

    if (meta[0] & ESF_TXDESC_RAW)
        return 0;

    if ((uint32_t)eb->len + NET80211_LLC_SNAP_LEN > NET80211_AMSDU_MAX_LEN)
        return 0;

    /* Ethernet header; EAPOL frames are never aggregated. */
    const uint8_t *frame = eb->desc->buf;
    uint32_t type_lo = frame[offsetof(struct net80211_ether_header, type) + 1];
    uint32_t ether_type =
        ((uint32_t)frame[offsetof(struct net80211_ether_header, type)] << 8) | type_lo;
    if (ether_type == NET80211_ETHERTYPE_EAPOL)
        return 0;

    uint32_t search_result;
    struct net80211_node *ni = ieee80211_search_node(
        PP_TXDESC_IFX(meta[4]), frame, &search_result);
    if (ni == NULL)
        return 0;

    if ((ni->flags & NODE_AMSDU_OK) != NODE_AMSDU_OK)
        return 0;

    /* SoftAP never aggregates group-addressed frames. */
    if (ni->vap->iface == NET80211_IFACE_AP && (frame[0] & 1u))
        return 0;

    meta = eb->ctrl;
    uint32_t tid = meta[1] & 15u;
    if (tid == TID_UNCLASSIFIED) {
        tid = ieee80211_classify(ni, eb);
        meta = eb->ctrl;
        meta[1] = (meta[1] & ~15u) | (tid & 15u);
    }

    if (!(ni->flags & IEEE80211_NODE_AMPDU_TX))
        return 1;

    /* The lookup uses the full classifier result, not the stored nibble. */
    const struct ieee80211_tx_ampdu *tap = ni->tx_ampdu[tid];
    return tap != NULL && (tap->txa_flags & IEEE80211_AGGR_AMSDU) != 0;
}
