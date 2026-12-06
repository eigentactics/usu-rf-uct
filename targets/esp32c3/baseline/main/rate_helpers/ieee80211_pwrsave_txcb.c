/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "pp/esf_buf.h"
#include "pp/mac_regs.h"

extern int ieee80211_set_tim(struct net80211_node *, int);

typedef uint32_t word32 __attribute__((__may_alias__));

static inline uint32_t load_word(const uint8_t *base, unsigned offset)
{
    return *(const volatile word32 *)(base + offset);
}

static inline void store_word(uint8_t *base, unsigned offset, uint32_t value)
{
    *(volatile word32 *)(base + offset) = value;
}

void ieee80211_pwrsave_txcb(struct net80211_node *node,
                            struct net80211_ebuf *tx)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *tx_bytes = (uint8_t *)tx;
    uint8_t *ctx = (uint8_t *)(uintptr_t)load_word(
        (const uint8_t *)&g_ic, offsetof(struct ieee80211com, ap_vif));
    uint32_t pending = load_word(
        node_bytes, offsetof(struct net80211_node, psq_state) +
                        offsetof(struct net80211_psq, tx_pending));

    if (pending != 0 && pending <= INT32_MAX) {
        store_word(node_bytes,
                   offsetof(struct net80211_node, psq_state) +
                       offsetof(struct net80211_psq, tx_pending),
                   pending - 1u);

        uint32_t total = load_word(ctx, offsetof(struct net80211_vap, ps_tx));
        store_word(ctx, offsetof(struct net80211_vap, ps_tx), total - 1u);

        if (load_word(ctx, offsetof(struct net80211_vap, nodes)) !=
            (uintptr_t)node) {
            const volatile uint8_t *info =
                (const volatile uint8_t *)(uintptr_t)load_word(
                    tx_bytes, offsetof(struct net80211_ebuf, txdesc));

            if (info[offsetof(struct esf_txdesc, tx_status)] == 1u) {  /* sent */
                uint32_t stamp =
                    *(const volatile uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;
                store_word(node_bytes,
                           offsetof(struct net80211_node, last_rx_time), stamp);
            }
        }
    }

    uint32_t queued = load_word(
        node_bytes, offsetof(struct net80211_node, psq_state) +
                        offsetof(struct net80211_psq, depth));
    pending = load_word(node_bytes,
                        offsetof(struct net80211_node, psq_state) +
                            offsetof(struct net80211_psq, tx_pending));

    if (queued + pending == 0u)
        (void)ieee80211_set_tim(node, 0);
}
