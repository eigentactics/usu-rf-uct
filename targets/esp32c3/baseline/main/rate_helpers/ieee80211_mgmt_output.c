/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/output.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void ieee80211_send_setup(struct net80211_node *,
                                 struct net80211_ebuf *, uint8_t, uint32_t,
                                 const uint8_t *, const uint8_t *,
                                 const uint8_t *);
extern int ieee80211_is_bufferable_mmpdu(struct net80211_ebuf *);
extern void ieee80211_setup_robust_mgmtframe(struct net80211_node *,
                                              struct net80211_ebuf *);
extern int add_mic_ie_bip(struct net80211_ebuf *);
extern void ic_ebuf_recycle_tx(struct net80211_ebuf *);
extern int ieee80211_pwrsave(struct net80211_node *, struct net80211_ebuf *);
extern int chm_is_at_home_channel(void);
extern int ic_tx_pkt(struct net80211_ebuf *);

typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint16_t u16_alias __attribute__((__may_alias__));

#define U32(p, off) (*(volatile u32_alias *)((p) + (off)))
#define U16(p, off) (*(volatile u16_alias *)((p) + (off)))
#define U8(p, off)  (*(volatile uint8_t *)((p) + (off)))

static inline uint8_t *load_ptr(uint8_t *base, unsigned offset)
{
    return (uint8_t *)(uintptr_t)U32(base, offset);
}

static inline void set_tx_flag(struct net80211_ebuf *eb)
{
    uint8_t *meta = load_ptr((uint8_t *)eb,
                             offsetof(struct net80211_ebuf, txdesc));
    U32(meta, offsetof(struct net80211_txdesc, cb_mask)) |=
        NET80211_TX_CB_BIT(NET80211_TX_CB_MGMT);   /* ieee80211_tx_mgt_cb on completion */
}

int ieee80211_mgmt_output(struct net80211_node *node,
                          struct net80211_ebuf *eb, int subtype)
{
    uint8_t *node_bytes = (uint8_t *)node;
    uint8_t *eb_bytes = (uint8_t *)eb;
    uint8_t *ic_bytes = (uint8_t *)&g_ic;
    struct net80211_vap *iface;
    if (node == 0 ||
        (iface = (struct net80211_vap *)load_ptr(
             node_bytes, offsetof(struct net80211_node, vap))) == 0) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_output.c", 1532);
        for (;;) {
        }
    }

    uint8_t mac[6];
    wifi_get_macaddr(load_ptr(ic_bytes,
                              offsetof(struct ieee80211com, sta_vif)) !=
                         (uint8_t *)iface,
                     mac);

    uint8_t *desc = load_ptr(eb_bytes, offsetof(struct net80211_ebuf, desc));
    uint32_t mode = U32((uint8_t *)iface,
                        offsetof(struct net80211_vap, iface));
    uint8_t *frame = load_ptr(desc, offsetof(struct net80211_lldesc, buf));
    const uint8_t *peer = node_bytes + offsetof(struct net80211_node, macaddr);
    ieee80211_send_setup(node, eb, (uint8_t)subtype, 16, mac, peer,
                         mode == 0 ? peer : mac);

    int bufferable = 0;
    if (U32((uint8_t *)iface, offsetof(struct net80211_vap, iface)) ==
        NET80211_IFACE_AP)
        bufferable = ieee80211_is_bufferable_mmpdu(eb);

    uint8_t *meta = load_ptr(eb_bytes,
                             offsetof(struct net80211_ebuf, txdesc));
    uint32_t tx_flags = U32(meta, offsetof(struct net80211_txdesc, cb_mask));
    uint32_t flags = U32(meta, offsetof(struct net80211_txdesc, flags));
    U32(meta, offsetof(struct net80211_txdesc, cb_mask)) =
        tx_flags | NET80211_TX_CB_BIT(NET80211_TX_CB_MGMT);

    if (flags & NET80211_TXDESC_ENCRYPT) {
        uint8_t fc1 = U8(frame, offsetof(struct net80211_frame, fc1));
        U8(frame, offsetof(struct net80211_frame, fc1)) =
            (uint8_t)(fc1 | IEEE80211_FC1_PROTECTED);

        uint8_t *node_iface = load_ptr(
            node_bytes, offsetof(struct net80211_node, vap));
        if (node_iface == load_ptr(ic_bytes,
                                  offsetof(struct ieee80211com, sta_vif)) &&
            U16(ic_bytes, offsetof(struct ieee80211com, sta_security) +
                              offsetof(struct net80211_sta_security,
                                       pmf_config)) != 0) {
            ieee80211_setup_robust_mgmtframe(node, eb);
        } else if ((uint8_t *)iface ==
                       load_ptr(ic_bytes,
                                offsetof(struct ieee80211com, ap_vif)) &&
                   U8(node_bytes,
                      offsetof(struct net80211_node, pmf_enabled)) != 0) {
            if ((U8(frame, offsetof(struct net80211_frame, addr1)) & 1u) ==
                0) {
                ieee80211_setup_robust_mgmtframe(node, eb);
            } else {
                U32(meta, offsetof(struct net80211_txdesc, flags)) =
                    flags & ~NET80211_TXDESC_ENCRYPT;
                U8(frame, offsetof(struct net80211_frame, fc1)) =
                    (uint8_t)(fc1 & ~IEEE80211_FC1_PROTECTED);
                if (add_mic_ie_bip(eb) != 0) {
                    ic_ebuf_recycle_tx(eb);
                    return -1;
                }
            }
        }
    }

    desc = load_ptr(eb_bytes, offsetof(struct net80211_ebuf, desc));
    uint32_t len = U16(eb_bytes, offsetof(struct net80211_ebuf, hdr_len));
    len += U16(eb_bytes, offsetof(struct net80211_ebuf, len));
    U32(desc, offsetof(struct net80211_lldesc, ctrl)) |= LLDESC_OWNER;
    U32(desc, offsetof(struct net80211_lldesc, ctrl)) |= LLDESC_EOF;
    U32(desc, offsetof(struct net80211_lldesc, ctrl)) &= ~LLDESC_SOSF;
    U32(desc, offsetof(struct net80211_lldesc, ctrl)) =
        (U32(desc, offsetof(struct net80211_lldesc, ctrl)) &
         ~LLDESC_LENGTH_M) |
                   ((len & LLDESC_SIZE_M) << LLDESC_LENGTH_S);

    mode = U32((uint8_t *)iface, offsetof(struct net80211_vap, iface));
    int disconnect = subtype == IEEE80211_FC0_SUBTYPE_DISASSOC ||
                     subtype == IEEE80211_FC0_SUBTYPE_DEAUTH;

    if (mode == NET80211_IFACE_STA) {
        if (disconnect)
            set_tx_flag(eb);
    } else if (mode == NET80211_IFACE_AP) {
        if (disconnect) {
            unsigned group =
                U8(frame, offsetof(struct net80211_frame, addr1)) & 1u;
            struct net80211_node *bss_node =
                (struct net80211_node *)load_ptr(
                    (uint8_t *)iface, offsetof(struct net80211_vap, nodes));

            if (group || node != bss_node) {
                if (!group) {
                    set_tx_flag(eb);
                    U8(node_bytes,
                       offsetof(struct net80211_node, disconnect_pending)) = 1;

                    void *timer = node_bytes +
                                  offsetof(struct net80211_node, inact_timer);
                    g_osi_funcs_p->_timer_disarm(timer);

                    uint8_t *nvs = (uint8_t *)g_wifi_nvs;
                    uint32_t timeout =
                        U8(nvs, offsetof(struct wifi_nvs, ap_dtim_period));
                    timeout *= U16(nvs,
                                   offsetof(struct wifi_nvs, bcn_interval));
                    g_osi_funcs_p->_timer_arm(timer, timeout * 3u, 0);

                    group = U8(frame,
                               offsetof(struct net80211_frame, addr1)) & 1u;
                }

                if (group &&
                    load_ptr((uint8_t *)iface,
                             offsetof(struct net80211_vap, nodes)) ==
                        node_bytes)
                    set_tx_flag(eb);

                mode = U32((uint8_t *)iface,
                           offsetof(struct net80211_vap, iface));
            }
        }

        if (mode == NET80211_IFACE_AP && bufferable != 0 &&
            (U32(node_bytes, offsetof(struct net80211_node, flags)) &
             NET80211_NODE_F_PWR_MGT) != 0)
            return ieee80211_pwrsave(node, eb);
    }

    if (chm_is_at_home_channel() != 0)
        return ic_tx_pkt(eb);

    uint8_t *tail = load_ptr(
        ic_bytes, offsetof(struct ieee80211com, pending_tx_tail));
    U32(eb_bytes, offsetof(struct net80211_ebuf, next)) = 0;
    U32(tail, 0) = (uint32_t)(uintptr_t)eb;
    U32(ic_bytes, offsetof(struct ieee80211com, pending_tx_tail)) =
        (uint32_t)(uintptr_t)(eb_bytes +
                              offsetof(struct net80211_ebuf, next));
    return 0;
}
