/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"

extern void wifi_log(int, int, int, const char *, ...);
extern struct net80211_ebuf *ieee80211_assoc_req_construct(
    struct net80211_node *, int);
extern struct net80211_ebuf *ieee80211_assoc_resp_construct(
    struct net80211_node *, int);
extern struct net80211_ebuf *ieee80211_auth_construct(
    struct net80211_node *, int);
extern struct net80211_ebuf *ieee80211_deauth_construct(
    struct net80211_node *, int);
extern struct net80211_ebuf *ieee80211_disassoc_construct(
    struct net80211_node *, int);
extern void ic_ebuf_recycle_tx(struct net80211_ebuf *);
extern void ieee80211_set_tx_desc(struct net80211_node *,
                                  struct net80211_ebuf *, uint32_t, uint32_t,
                                  uint32_t);
extern void ieee80211_set_tx_pti(struct net80211_ebuf *, uint32_t);
extern int ieee80211_mgmt_output(struct net80211_node *,
                                 struct net80211_ebuf *, int);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

int ieee80211_send_mgmt(struct net80211_node *node, int subtype, int arg)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *ic_bytes = (uint8_t *)&g_ic;
    struct net80211_ebuf *buf = 0;
    uint32_t pti = 6;

    if (!node || *(const alias_u32 *)(node_bytes +
                                     offsetof(struct net80211_node, vap)) ==
                     0) {
        wifi_log(1, 0x800, 1, "%s %d\n",
                 "ieee80211_output.c", 0x114f);
        for (;;) {
        }
    }

    switch (subtype) {
    case IEEE80211_FC0_SUBTYPE_ASSOC_REQ:
    case IEEE80211_FC0_SUBTYPE_REASSOC_REQ:
        if (ic_bytes[offsetof(struct ieee80211com, send_reassoc)] != 0) {
            ic_bytes[offsetof(struct ieee80211com, send_reassoc)] = 0;
            subtype = IEEE80211_FC0_SUBTYPE_REASSOC_REQ;
        }
        buf = ieee80211_assoc_req_construct(node, subtype);
        break;

    case IEEE80211_FC0_SUBTYPE_ASSOC_RESP:
    case IEEE80211_FC0_SUBTYPE_REASSOC_RESP:
        buf = ieee80211_assoc_resp_construct(node, arg);
        if (arg != 0) {
            volatile alias_u32 *flags = (volatile alias_u32 *)(
                node_bytes + offsetof(struct net80211_node, flags));
            *flags = *flags & ~NET80211_NODE_F_ASSOC_PENDING;
        }
        break;

    case IEEE80211_FC0_SUBTYPE_DISASSOC:
        buf = ieee80211_disassoc_construct(node, arg);
        pti = 7;
        break;

    case IEEE80211_FC0_SUBTYPE_AUTH:
        buf = ieee80211_auth_construct(node, arg);
        break;

    case IEEE80211_FC0_SUBTYPE_DEAUTH:
        buf = ieee80211_deauth_construct(node, arg);
        pti = 7;
        break;

    default:
        break;
    }

    if (!buf) {
        ic_ebuf_recycle_tx(0);
        return 1;
    }

    ieee80211_set_tx_desc(node, buf, 7, 0, 0);
    ieee80211_set_tx_pti(buf, pti);
    return ieee80211_mgmt_output(node, buf, subtype);
}
