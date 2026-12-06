/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/output.h"

extern int hostap_query_mac_in_list(const uint8_t *, uint32_t);
extern void hostap_add_in_mac_list(const uint8_t *, uint32_t);
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern struct net80211_ebuf *ieee80211_alloc_deauth(
    struct net80211_node *, const uint8_t *, uint16_t);
extern void ieee80211_send_setup(struct net80211_node *,
                                 struct net80211_ebuf *, uint8_t, uint32_t,
                                 const uint8_t *, const uint8_t *,
                                 const uint8_t *);
extern void ieee80211_set_tx_desc(struct net80211_node *,
                                  struct net80211_ebuf *, uint32_t, uint32_t,
                                  uint32_t);
extern int chm_is_at_home_channel(void);
extern int ic_tx_pkt(struct net80211_ebuf *);

typedef uint32_t word32 __attribute__((__may_alias__));
typedef uint16_t word16 __attribute__((__may_alias__));

static inline volatile word32 *word_at(void *base, unsigned offset)
{
    return (volatile word32 *)(void *)((uint8_t *)base + offset);
}

int ieee80211_send_deauth_no_bss(struct net80211_node *node,
                                const uint8_t *dst,
                                uint16_t reason)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *ic_bytes = (uint8_t *)&g_ic;
    _Alignas(8) uint8_t src[6];
    uint32_t ic;

    if (hostap_query_mac_in_list(dst, 0) != 0) {
        wifi_log(1, 8, 2, "no need to send deauth when softap is sending deauth");
        return 1;
    }

    if (node == 0 ||
        (ic = *word_at(node_bytes, offsetof(struct net80211_node, vap))) ==
            0) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_output.c", 0x1339);
        for (;;) {
        }
    }

    wifi_get_macaddr(*word_at(ic_bytes,
                              offsetof(struct ieee80211com, sta_vif)) != ic,
                     src);

    struct net80211_ebuf *buf = ieee80211_alloc_deauth(node, dst, reason);
    if (buf == 0)
        return 1;

    volatile word32 *header =
        (volatile word32 *)(uintptr_t)*word_at(
            buf, offsetof(struct net80211_ebuf, desc));
    uint32_t len = *(const volatile word16 *)(const void *)(
        (const uint8_t *)buf + offsetof(struct net80211_ebuf, hdr_len));
    len += *(const volatile word16 *)(const void *)(
        (const uint8_t *)buf + offsetof(struct net80211_ebuf, len));

    *header |= LLDESC_OWNER;
    *header |= LLDESC_EOF;
    *header &= ~LLDESC_SOSF;
    *header = (*header & ~LLDESC_LENGTH_M) | ((len & LLDESC_SIZE_M) << LLDESC_LENGTH_S);

    ieee80211_send_setup(node, buf, IEEE80211_FC0_SUBTYPE_DEAUTH, 16,
                         src, dst, src);
    ieee80211_set_tx_desc(node, buf, 7, 16, 0);

    void *tx_desc = (void *)(uintptr_t)*word_at(
        buf, offsetof(struct net80211_ebuf, txdesc));
    *word_at(tx_desc, offsetof(struct net80211_txdesc, cb_mask)) |=
        NET80211_TX_CB_BIT(NET80211_TX_CB_MGMT);
    hostap_add_in_mac_list(dst, 0);

    if (chm_is_at_home_channel() != 0)
        return ic_tx_pkt(buf);

    volatile word32 *tail =
        (volatile word32 *)(uintptr_t)*word_at(
            ic_bytes, offsetof(struct ieee80211com, pending_tx_tail));
    *word_at(buf, offsetof(struct net80211_ebuf, next)) = 0;
    *tail = (uint32_t)(uintptr_t)buf;
    *word_at(ic_bytes, offsetof(struct ieee80211com, pending_tx_tail)) =
        (uint32_t)(uintptr_t)((uint8_t *)buf +
                              offsetof(struct net80211_ebuf, next));
    return 0;
}
