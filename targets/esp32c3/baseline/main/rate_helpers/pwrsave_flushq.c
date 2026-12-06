/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern int chm_is_at_home_channel(void);
extern void ic_tx_pkt(struct net80211_ebuf *);
extern void ic_ebuf_recycle_tx(struct net80211_ebuf *);

typedef uint32_t word32 __attribute__((__may_alias__));

static inline uint32_t load32(const uint8_t *p)
{
    return *(const volatile word32 *)p;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(volatile word32 *)p = value;
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static inline void store_ptr(uint8_t *p, const uint8_t *value)
{
    store32(p, (uint32_t)(uintptr_t)value);
}

void pwrsave_flushq(struct net80211_node *node, uint32_t mode)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *stats = load_ptr((const uint8_t *)&g_ic +
                              offsetof(struct ieee80211com, ap_vif));

    if (node == 0)
        return;

    if (load32(node_bytes + offsetof(struct net80211_node, psq_state) +
               offsetof(struct net80211_psq, head)) != 0) {
        for (;;) {
            struct net80211_ebuf *pkt = (struct net80211_ebuf *)load_ptr(
                node_bytes + offsetof(struct net80211_node, psq_state) +
                offsetof(struct net80211_psq, head));
            if (pkt == 0) {
                store32(node_bytes +
                            offsetof(struct net80211_node, psq_state) +
                            offsetof(struct net80211_psq, tail),
                        0);
                store32(node_bytes +
                            offsetof(struct net80211_node, psq_state) +
                            offsetof(struct net80211_psq, queued),
                        0);
                break;
            }

            uint8_t *pkt_bytes = (uint8_t *)pkt;
            uint8_t *meta = load_ptr(pkt_bytes +
                                     offsetof(struct net80211_ebuf, txdesc));
            uint8_t *buf = load_ptr(pkt_bytes +
                                    offsetof(struct net80211_ebuf, desc));
            uint32_t flags = load32(meta);
            uintptr_t frame = (uintptr_t)load32(
                buf + offsetof(struct net80211_lldesc, buf));
            if (flags & UINT32_C(0x40000))
                frame += 8;

            uint8_t *next = load_ptr(pkt_bytes +
                                     offsetof(struct net80211_ebuf, next));
            if (next != 0) {
                volatile uint8_t *fc1 = (volatile uint8_t *)(
                    frame + offsetof(struct net80211_frame, fc1));
                *fc1 = (uint8_t)(*fc1 | IEEE80211_FC1_MORE_DATA);
            }

            if (mode == 0) {
                if (chm_is_at_home_channel()) {
                    ic_tx_pkt(pkt);
                } else {
                    uint8_t *tail_slot = load_ptr((const uint8_t *)&g_ic +
                        offsetof(struct ieee80211com, pending_tx_tail));
                    store32(pkt_bytes + offsetof(struct net80211_ebuf, next), 0);
                    store_ptr(tail_slot, pkt_bytes);
                    store_ptr((uint8_t *)&g_ic +
                                  offsetof(struct ieee80211com, pending_tx_tail),
                              pkt_bytes + offsetof(struct net80211_ebuf, next));
                }

                store32(node_bytes +
                            offsetof(struct net80211_node, psq_state) +
                            offsetof(struct net80211_psq, tx_pending),
                        load32(node_bytes +
                               offsetof(struct net80211_node, psq_state) +
                               offsetof(struct net80211_psq, tx_pending)) + 1u);
                store32(stats + offsetof(struct net80211_vap, ps_tx),
                        load32(stats + offsetof(struct net80211_vap, ps_tx)) +
                            1u);
            } else {
                if (mode != 1) {
                    uint32_t now =
                        load32((const uint8_t *)(uintptr_t)UINT32_C(0x60035000));
                    uint32_t timestamp = load32(
                        meta + offsetof(struct net80211_txdesc, timestamp));
                    if ((uint32_t)(now - timestamp) < mode)
                        return;
                }

                store32(node_bytes +
                            offsetof(struct net80211_node, psq_state) +
                            offsetof(struct net80211_psq, dropped),
                        load32(node_bytes +
                               offsetof(struct net80211_node, psq_state) +
                               offsetof(struct net80211_psq, dropped)) + 1u);
                store32(stats + offsetof(struct net80211_vap, ps_dropped),
                        load32(stats +
                               offsetof(struct net80211_vap, ps_dropped)) + 1u);
                ic_ebuf_recycle_tx(pkt);
            }

            store32(node_bytes + offsetof(struct net80211_node, psq_state) +
                        offsetof(struct net80211_psq, depth),
                    load32(node_bytes +
                           offsetof(struct net80211_node, psq_state) +
                           offsetof(struct net80211_psq, depth)) - 1u);
            store32(stats + offsetof(struct net80211_vap, ps_queued),
                    load32(stats + offsetof(struct net80211_vap, ps_queued)) -
                        1u);
            uint32_t count = load32(node_bytes +
                offsetof(struct net80211_node, psq_state) +
                offsetof(struct net80211_psq, queued));
            store_ptr(node_bytes + offsetof(struct net80211_node, psq_state) +
                          offsetof(struct net80211_psq, head),
                      next);
            store32(node_bytes + offsetof(struct net80211_node, psq_state) +
                        offsetof(struct net80211_psq, queued),
                    count - 1u);
        }
    }

    store32(node_bytes + offsetof(struct net80211_node, psq_state) +
                offsetof(struct net80211_psq, depth),
            0);
}
