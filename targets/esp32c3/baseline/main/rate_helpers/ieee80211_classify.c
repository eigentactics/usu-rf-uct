/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/frame.h"
#include "net80211/output.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void ic_trc_set_per_pkt_rate(void *, uint32_t);
extern uint32_t __bswapsi2(uint32_t);

static inline __attribute__((always_inline)) uint8_t *load_ptr(const uint8_t *p)
{
    uint8_t *value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static unsigned load_be16(const uint8_t *p)
{
    return ((unsigned)p[0] << 8) | p[1];
}

#define IC_FIELD(member) \
    ((const uint8_t *)&g_ic + offsetof(struct ieee80211com, member))
#define NODE_FIELD(node, member) \
    ((const uint8_t *)(node) + offsetof(struct net80211_node, member))
#define EBUF_FIELD(eb, member) \
    ((const uint8_t *)(eb) + offsetof(struct net80211_ebuf, member))
#define LLDESC_FIELD(desc, member) \
    ((const uint8_t *)(desc) + offsetof(struct net80211_lldesc, member))
#define TXDESC_FIELD(desc, member) \
    ((const uint8_t *)(desc) + offsetof(struct net80211_txdesc, member))

int ieee80211_classify(uint8_t *node, uint8_t *eb)
{
    static const uint8_t downgrade[4][2] = {
        {1, 5}, {2, 0}, {3, 1}, {3, 1}
    };
    const uint8_t *frame =
        load_ptr(LLDESC_FIELD(load_ptr(EBUF_FIELD(eb, desc)), buf));
    const uint8_t *txdesc = load_ptr(EBUF_FIELD(eb, txdesc));
    const int extended =
        (load_u32(TXDESC_FIELD(txdesc, flags)) & NET80211_TXDESC_AMSDU) != 0;
    /* EtherType: after the LLC/SNAP header of an A-MSDU subframe (14 + 6),
       else in the Ethernet header. */
    const unsigned type_offset =
        extended ? 20u : offsetof(struct net80211_ether_header, type);
    const unsigned type = frame[type_offset] |
                          ((unsigned)frame[type_offset + 1] << 8);
    const uint8_t *payload = frame + type_offset + 2;
    unsigned node_mode;
    unsigned ac;
    int priority;

    if (type == NET80211_ETHERTYPE_EAPOL_LE || type == NET80211_ETHERTYPE_WAPI_LE)
        goto set_rate;

    node_mode = node[755];   /* node +0x2f3 (node.h names it sig) */
    if (node_mode == 0 &&
        load_u32(NODE_FIELD(node, vap)) == load_u32(IC_FIELD(sta_vif)) &&
        type == NET80211_ETHERTYPE_ARP_LE)
        goto set_rate;

    if (type == NET80211_ETHERTYPE_IP_LE) {
        /* IPv4 protocol byte (14 + 9) is UDP; ports at 14 + 20 */
        if (!extended && frame[23] == 17 && node_mode == 0) {
            const unsigned source = load_be16(frame + 34);
            const unsigned dest = load_be16(frame + 36);
            if (source == 67 || source == 68 || source == 53 || dest == 53) {
                wifi_log(1, 64, 4, "eb is dhcp or dns sport = %lu, dport = %lu", (unsigned long)source, (unsigned long)dest);
                goto set_rate;
            }
        }
        priority = payload[1] >> 5;
    } else if (type == NET80211_ETHERTYPE_IPV6_LE) {
        priority = (int)((__bswapsi2(load_u32(payload)) >> 25) & 7u);
    } else {
        priority = type == 0xeeeeu ? 5 : 0;
    }

    if ((frame[0] & 1u) != 0 ||
        (load_u32(NODE_FIELD(node, flags)) & NET80211_NODE_F_QOS) == 0)
        priority = 7;
    goto apply_ac;

set_rate:
    ic_trc_set_per_pkt_rate(eb, 1);
    priority = 7;

apply_ac:
    if (priority == 0 || priority == 3)
        ac = 2;
    else if (priority <= 2)
        return priority;
    else
        ac = priority < 6;

    while (node[offsetof(struct net80211_node, wme_ac_params) +
                sizeof(struct net80211_wme_ac_params) * ac +
                offsetof(struct net80211_wme_ac_params, acm)] != 0) {
        priority = downgrade[ac][1];
        ac = downgrade[ac][0];
        if (ac == 3)
            break;
    }

    return priority;
}
