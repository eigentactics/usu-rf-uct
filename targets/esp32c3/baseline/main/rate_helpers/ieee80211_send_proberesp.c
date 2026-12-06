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

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern struct net80211_ebuf *ieee80211_alloc_proberesp(
    struct net80211_node *, uint32_t);
extern void ieee80211_send_setup(struct net80211_node *,
                                 struct net80211_ebuf *, uint8_t, uint32_t,
                                 const uint8_t *, const uint8_t *,
                                 const uint8_t *);
extern void ieee80211_set_tx_desc(struct net80211_node *,
                                  struct net80211_ebuf *, uint32_t, uint32_t,
                                  uint32_t);
extern int chm_is_at_home_channel(void);
extern int ic_tx_pkt(struct net80211_ebuf *);
extern void ic_ebuf_recycle_tx(struct net80211_ebuf *);

static uint32_t proberesp_load_u32(const void *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t proberesp_load_u16(const void *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

int ieee80211_send_proberesp(struct net80211_node *node, const uint8_t *dst,
                            uint32_t flags)
{
    uint32_t ic_word;
    uint8_t mac[6];
    struct net80211_ebuf *eb;
    volatile uint32_t *desc;
    uint32_t length_bits;

    if (node == NULL ||
        (ic_word = proberesp_load_u32(
             (const uint8_t *)node + offsetof(struct net80211_node, vap))) ==
            0) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_output.c", 0x12d4);
        for (;;) {
        }
    }

    wifi_get_macaddr(proberesp_load_u32(
                         (const uint8_t *)&g_ic +
                         offsetof(struct ieee80211com, sta_vif)) != ic_word,
                     mac);
    eb = ieee80211_alloc_proberesp(node, flags);
    if (eb == NULL)
        return 1;

    memcpy(&desc, (uint8_t *)eb + offsetof(struct net80211_ebuf, desc),
           sizeof desc);
    length_bits = (((uint32_t)proberesp_load_u16(
                        (const uint8_t *)eb +
                        offsetof(struct net80211_ebuf, hdr_len)) +
                    (uint32_t)proberesp_load_u16(
                        (const uint8_t *)eb +
                        offsetof(struct net80211_ebuf, len))) & LLDESC_SIZE_M)
                  << LLDESC_LENGTH_S;

    *desc |= LLDESC_OWNER;
    *desc |= LLDESC_EOF;
    *desc &= ~LLDESC_SOSF;
    *desc = (*desc & ~LLDESC_LENGTH_M) | length_bits;

    ieee80211_send_setup(node, eb, IEEE80211_FC0_SUBTYPE_PROBE_RESP, 16,
                         mac, dst, mac);
    ieee80211_set_tx_desc(node, eb, 7, 16, 1);

    if (chm_is_at_home_channel())
        return ic_tx_pkt(eb);

    ic_ebuf_recycle_tx(eb);
    return 0;
}
