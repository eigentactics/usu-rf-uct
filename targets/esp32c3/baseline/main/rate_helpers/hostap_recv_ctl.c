/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern void ieee80211_recv_bar(void *, void *, uint32_t);
extern void ieee80211_send_deauth_no_bss(void *, const uint8_t *, uint32_t);
extern int ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void cnx_node_leave(void *);
extern void ieee80211_send_nulldata(void *);
extern void ieee80211_set_tim(void *, uint32_t);
extern int chm_is_at_home_channel(void);
extern int ic_tx_pkt(struct net80211_ebuf *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u32(uint8_t *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

static uint8_t *load_ptr(const uint8_t *p)
{
    uint8_t *value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_ptr(uint8_t *p, uint8_t *value)
{
    memcpy(p, &value, sizeof value);
}

void hostap_recv_ctl(struct net80211_node *node,
                     struct net80211_ebuf *rx, uint32_t subtype)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *rx_bytes = (uint8_t *)rx;

    if (subtype == IEEE80211_FC0_SUBTYPE_BAR) {
        ieee80211_recv_bar(node, rx, subtype);
        return;
    }
    if (subtype != IEEE80211_FC0_SUBTYPE_PS_POLL)
        return;

    /* Retail asserts a node on the PS-Poll path: report and stop (C2-1). */
    if (node == NULL) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_hostap.c", 3536);
        for (;;) {
        }
    }
    uint8_t *ap = load_ptr((const uint8_t *)&g_ic +
                           offsetof(struct ieee80211com, ap_vif));
    uint8_t *frame = load_ptr(load_ptr(
        rx_bytes + offsetof(struct net80211_ebuf, desc)) +
        offsetof(struct net80211_lldesc, buf));
    uint32_t aid = load_u16(
        node_bytes + offsetof(struct net80211_node, associd)) & 0x3fffu;

    if (aid == 0) {
        if (node == (struct net80211_node *)load_ptr(
                        ap + offsetof(struct net80211_vap, nodes))) {
            ieee80211_send_deauth_no_bss(
                node, frame + offsetof(struct net80211_bar_frame, ta), 7);
        } else if (ieee80211_send_mgmt(node, 0xa0u, 7) != 0) {
            cnx_node_leave(node);
        }
        return;
    }

    if (aid != (load_u16(frame +
                         offsetof(struct net80211_bar_frame, duration)) &
                0x3fffu))
        return;

    uint8_t *tx = load_ptr(
        node_bytes + offsetof(struct net80211_node, psq) +
        offsetof(struct net80211_psq, head));
    if (tx == NULL) {
        if (load_u32(node_bytes + offsetof(struct net80211_node, psq) +
                     offsetof(struct net80211_psq, tx_pending)) == 0) {
            ieee80211_send_nulldata(node);
            ieee80211_set_tim(node, 0);
        }
        return;
    }

    uint32_t remaining = load_u32(
        node_bytes + offsetof(struct net80211_node, psq) +
        offsetof(struct net80211_psq, depth)) - 1u;
    uint32_t ap_queued = load_u32(
        ap + offsetof(struct net80211_vap, ps_queued)) - 1u;
    store_u32(node_bytes + offsetof(struct net80211_node, psq) +
              offsetof(struct net80211_psq, depth), remaining);
    store_u32(ap + offsetof(struct net80211_vap, ps_queued), ap_queued);

    uint8_t *next = NULL;
    if (remaining != 0)
        next = load_ptr(tx + offsetof(struct net80211_ebuf, next));
    else
        store_u32(node_bytes + offsetof(struct net80211_node, psq) +
                  offsetof(struct net80211_psq, tail), 0);

    uint8_t *tx_meta = load_ptr(
        tx + offsetof(struct net80211_ebuf, txdesc));
    store_ptr(node_bytes + offsetof(struct net80211_node, psq) +
              offsetof(struct net80211_psq, head), next);
    uint32_t tx_flags = load_u32(tx_meta);
    store_u32(node_bytes + offsetof(struct net80211_node, psq) +
                  offsetof(struct net80211_psq, queued),
              load_u32(node_bytes + offsetof(struct net80211_node, psq) +
                       offsetof(struct net80211_psq, queued)) - 1u);

    uint8_t *tx_frame = load_ptr(load_ptr(
        tx + offsetof(struct net80211_ebuf, desc)) +
        offsetof(struct net80211_lldesc, buf));
    if ((tx_flags & 0x40000u) != 0)
        tx_frame += 8;

    if (remaining != 0)
        tx_frame[offsetof(struct net80211_frame, fc1)] |=
            IEEE80211_FC1_MORE_DATA;

    if (chm_is_at_home_channel() != 0) {
        (void)ic_tx_pkt((struct net80211_ebuf *)tx);
    } else {
        uint8_t *tail_link = load_ptr(
            (const uint8_t *)&g_ic +
            offsetof(struct ieee80211com, pending_tx_tail));

        /* Retail enqueues the RX ebuf here, not the dequeued PS frame. */
        store_ptr(rx_bytes + offsetof(struct net80211_ebuf, next), NULL);
        store_ptr(tail_link, rx_bytes);
        store_ptr((uint8_t *)&g_ic +
                      offsetof(struct ieee80211com, pending_tx_tail),
                  rx_bytes + offsetof(struct net80211_ebuf, next));
    }

    store_u32(node_bytes + offsetof(struct net80211_node, psq) +
                  offsetof(struct net80211_psq, tx_pending),
              load_u32(node_bytes + offsetof(struct net80211_node, psq) +
                       offsetof(struct net80211_psq, tx_pending)) + 1u);
    store_u32(ap + offsetof(struct net80211_vap, ps_tx),
              load_u32(ap + offsetof(struct net80211_vap, ps_tx)) + 1u);
}
