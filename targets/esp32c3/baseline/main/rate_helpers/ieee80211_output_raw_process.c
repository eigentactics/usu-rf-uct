/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "net80211/frame.h"
#include "net80211/output.h"
#include "pp/esf_buf.h"
#include "pp/mac_regs.h"
#include "pp/pp.h"

extern void ic_ebuf_recycle_tx(void *);
extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void *cnx_node_search(const uint8_t *);
extern int ppTxPkt(void *, uint32_t);

typedef uint32_t raw_word_t __attribute__((__may_alias__));
typedef uint16_t raw_half_t __attribute__((__may_alias__));

static uint16_t s_raw_seq = 1;

static inline volatile raw_word_t *raw_word(void *p)
{
    return (volatile raw_word_t *)p;
}

static inline volatile raw_half_t *raw_half(void *p)
{
    return (volatile raw_half_t *)p;
}

static inline uint8_t *raw_pointer(void *p)
{
    return (uint8_t *)(uintptr_t)*raw_word(p);
}

#define IC_FIELD(member) \
    ((uint8_t *)&g_ic + offsetof(struct ieee80211com, member))
#define EBUF_FIELD(eb, member) \
    ((uint8_t *)(eb) + offsetof(struct net80211_ebuf, member))
#define LLDESC_FIELD(desc, member) \
    ((uint8_t *)(desc) + offsetof(struct net80211_lldesc, member))
#define TXDESC_FIELD(desc, member) \
    ((uint8_t *)(desc) + offsetof(struct net80211_txdesc, member))
#define VAP_FIELD(vap, member) \
    ((uint8_t *)(vap) + offsetof(struct net80211_vap, member))
#define NODE_FIELD(node, member) \
    ((uint8_t *)(node) + offsetof(struct net80211_node, member))

int ieee80211_output_raw_process(uint32_t ifx, uint8_t *eb)
{
    uint8_t *iface = raw_pointer(IC_FIELD(sta_vif));
    if (ifx == NET80211_IFACE_AP)
        iface = raw_pointer(IC_FIELD(ap_vif));

    if (iface == NULL) {
        ic_ebuf_recycle_tx(eb);
        wifi_log(1, 64, 2, "conn is released");
        return 258;
    }

    uint8_t *tx = raw_pointer(EBUF_FIELD(eb, txdesc));
    uint8_t *desc = raw_pointer(EBUF_FIELD(eb, desc));
    uint32_t flags = *raw_word(TXDESC_FIELD(tx, flags));
    uint8_t *frame = raw_pointer(LLDESC_FIELD(desc, buf));
    if (flags & ESF_TXDESC_PREFIXED)
        frame += sizeof(struct pp_tx_prefix);

    uint32_t length = *raw_half(EBUF_FIELD(eb, hdr_len));
    length += *raw_half(EBUF_FIELD(eb, len));

    volatile raw_word_t *control = raw_word(LLDESC_FIELD(desc, ctrl));
    *control |= LLDESC_OWNER;
    *control |= LLDESC_EOF;
    *control &= ~LLDESC_SOSF;
    *control = (*control & ~LLDESC_LENGTH_M) |
               ((length & LLDESC_SIZE_M) << LLDESC_LENGTH_S);

    *(volatile uint8_t *)TXDESC_FIELD(tx, classification) = 7;
    uint32_t timestamp = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;
    *raw_word(TXDESC_FIELD(tx, timestamp)) = timestamp;
    *raw_word(TXDESC_FIELD(tx, control)) =
        (*raw_word(TXDESC_FIELD(tx, control)) & ~PP_TXDESC_IFX_MASK) |
        ((ifx & 1u) << 19);

    /* group-addressed addr1: no ACK */
    if (*(volatile uint8_t *)(frame + offsetof(struct net80211_frame, addr1)) & 1u)
        *raw_word(TXDESC_FIELD(tx, flags)) = flags | ESF_TXDESC_NO_ACK_MASK;

    flags = *raw_word(TXDESC_FIELD(tx, flags));
    int assign_seq = (flags & NET80211_TXDESC_RAW_SYS_SEQ) != 0;
    if (assign_seq)
        *raw_word(TXDESC_FIELD(tx, flags)) = flags & ~NET80211_TXDESC_RAW_SYS_SEQ;

    uint8_t mac[6];
    wifi_get_macaddr(ifx, mac);
    int local_source =
        memcmp(mac, frame + offsetof(struct net80211_frame, addr2), sizeof mac) == 0;

    uint8_t *node = NULL;
    int matching_node = 0;
    if (*raw_word(VAP_FIELD(iface, state)) == NET80211_S_RUN) {
        if (ifx == NET80211_IFACE_STA) {
            node = raw_pointer(VAP_FIELD(iface, bss));
            if (node != NULL)
                matching_node =
                    memcmp(NODE_FIELD(node, macaddr),
                           frame + offsetof(struct net80211_frame, addr1),
                           sizeof mac) == 0;
        } else {
            node = cnx_node_search(frame + offsetof(struct net80211_frame, addr1));
            matching_node = node != NULL;
        }
    }

    if (assign_seq) {
        volatile raw_half_t *counter =
            local_source && matching_node
                ? raw_half(NODE_FIELD(node, txseqs) +
                           IEEE80211_NONQOS_TID * sizeof(uint16_t))
                                          : raw_half(&s_raw_seq);
        uint16_t seq = *counter;
        *counter = (uint16_t)(seq + 1u);
        *raw_half(frame + offsetof(struct net80211_frame, seq_ctrl)) =
            (uint16_t)((uint32_t)seq << IEEE80211_SEQ_SEQ_SHIFT);
    }

    if (ppTxPkt(eb, 1) != 0)
        wifi_log(1, 64, 2, "tx op fail");
    return 0;
}
