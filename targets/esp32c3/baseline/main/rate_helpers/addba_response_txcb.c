/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/frame.h"
#include "pp/esf_buf.h"
#include "pp/pp.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern struct net80211_node *cnx_node_search(uint8_t *);
extern int addba_get_rap_from_private(struct net80211_node *, void *,
                                      struct ieee80211_rx_ampdu **);
extern void ic_add_rx_ba(uint8_t, uint8_t, uint8_t *, uint8_t,
                         uint16_t, uint32_t);

/* Tx-done callback for the ADDBA response sent by ht_send_action_ba_addba(). */
void addba_response_txcb(struct net80211_ebuf *eb)
{
    if (eb == NULL) {
        wifi_log(1, 1024, 1, "addba response invalid param");
        return;
    }

    const uint8_t *desc = (const uint8_t *)eb->ctrl;
    unsigned iface = PP_TXDESC_IFX(*(const uint32_t *)(desc + offsetof(struct esf_txdesc, word4)));
    uint8_t *frame = eb->desc->buf;
    uint8_t *addr = frame + offsetof(struct net80211_frame, addr1);
    struct ieee80211_rx_ampdu *rap = NULL;
    struct net80211_node *ni;

    if (iface == NET80211_IFACE_STA) {
        struct net80211_vap *vap = net80211_sta_vap();
        if (vap == NULL) {
            wifi_log(1, 1024, 1, "addba response cb: sta conn deleted");
            return;
        }

        ni = vap->bss;
        if (ni == NULL) {
            wifi_log(1, 1024, 1, "addba response cb: sta bss deleted");
            return;
        }

        const uint8_t *peer = ni->macaddr;
        if (memcmp(addr, peer, 6) != 0) {
            wifi_log(1, 1024, 1,
                     "addba response cb: bssid change from %02x:%02x:%02x:%02x:%02x:%02x to %02x:%02x:%02x:%02x:%02x:%02x",
                     (unsigned)addr[0], (unsigned)addr[1],
                     (unsigned)addr[2], (unsigned)addr[3],
                     (unsigned)addr[4], (unsigned)addr[5],
                     (unsigned)peer[0], (unsigned)peer[1],
                     (unsigned)peer[2], (unsigned)peer[3],
                     (unsigned)peer[4], (unsigned)peer[5]);
            return;
        }
    } else {
        if (g_ic.ap_vif == NULL) {
            wifi_log(1, 1024, 1, "addba response cb: ap conn deleted");
            return;
        }

        ni = cnx_node_search(addr);
        if (ni == NULL) {
            wifi_log(1, 1024, 1, "addba response cb: ap bss deleted");
            return;
        }
    }

    int tid = addba_get_rap_from_private(ni, eb, &rap);
    if (rap == NULL || tid == -1)
        return;

    uint32_t flags = rap->rxa_flags;
    if ((flags & IEEE80211_AGGR_XCHGPEND) == 0)
        return;

    if (rap->rxa_status != 0) {
        wifi_log(1, 1024, 1, "addba response cb: status %d not success, no need to configure hardware", (int)rap->rxa_status);
        return;
    }

    desc = (const uint8_t *)eb->ctrl;
    uint8_t ba_index = (uint8_t)rap->rxa_ba_index;
    uint8_t hw_status = desc[offsetof(struct esf_txdesc, tx_status)];
    rap->rxa_flags = (flags & ~(uint32_t)IEEE80211_AGGR_XCHGPEND) |
                     IEEE80211_AGGR_RUNNING | IEEE80211_AGGR_WAITRX;
    rap->rxa_hw_status = hw_status;
    uint16_t start = rap->rxa_start;
    rap->rxa_private = NULL;

    ic_add_rx_ba((uint8_t)iface, ba_index, ni->macaddr, (uint8_t)tid,
                 start, 64);
}
