/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <inttypes.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/wifi_defs.h"
#include "net80211/output.h"
#include "pp/esf_buf.h"
#include "pp/pp.h"

extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern uint8_t g_hmac_cnt[];
extern void *s_encap_amsdu_func;
extern uint32_t s_tx_cacheq[2];

extern void wifi_log(int, int, int, const char *, ...);
extern int chm_is_at_home_channel(void);
extern int ieee80211_output_pending_eb(void);
extern int config_is_cache_tx_buf_enabled(void);
extern void *ieee80211_search_node(uint32_t, const uint8_t *, uint32_t *);
extern int is_wapi_alloc_tx_buf(void *);
extern void *ieee80211_wapi_alloc_tx_buf(void *, uint32_t);
extern void *ic_ebuf_alloc(uint32_t, uint32_t, uint32_t);
extern void ieee80211_copy_eb_header(void *, void *);
extern void ieee80211_recycle_cache_eb(void *);
extern int ieee80211_output_raw_process(uint32_t, void *);
extern void ic_ebuf_recycle_tx(void *);
extern uint32_t ieee80211_classify(void *, void *);
extern void *ieee80211_encap_esfbuf(void *, void *, uint32_t);
extern int ieee80211_pwrsave(void *, void *);
extern int ppTxPkt(void *, uint32_t);

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef void (*lock_fn)(void *);
typedef void (*amsdu_fn)(uint8_t **);

static inline uint32_t load32(const void *base, unsigned offset)
{
    return *(const alias_u32 *)((const uint8_t *)base + offset);
}

static inline uint16_t load16(const void *base, unsigned offset)
{
    return *(const alias_u16 *)((const uint8_t *)base + offset);
}

static inline void store32(void *base, unsigned offset, uint32_t value)
{
    *(alias_u32 *)((uint8_t *)base + offset) = value;
}

static inline void store16(void *base, unsigned offset, uint16_t value)
{
    *(alias_u16 *)((uint8_t *)base + offset) = value;
}

static inline uint8_t *load_ptr(const void *base, unsigned offset)
{
    return (uint8_t *)(uintptr_t)load32(base, offset);
}

static inline uint32_t ptr_word(const void *ptr)
{
    return (uint32_t)(uintptr_t)ptr;
}

int ieee80211_output_process(void)
{
    uint32_t search_result = 0;
    uint8_t *eb;
    int at_home = chm_is_at_home_channel();

    if (load32(&g_ic, offsetof(struct ieee80211com, pending_tx_head)) != 0 &&
        at_home)
        ieee80211_output_pending_eb();

    for (;;) {
        ((lock_fn)g_osi_funcs_p[21])(g_wifi_global_lock);
        uint8_t *cached = load_ptr(s_tx_cacheq, 0);
        if (cached != 0) {
            uint32_t next =
                load32(cached, offsetof(struct net80211_ebuf, next));
            s_tx_cacheq[0] = next;
            if (next == 0)
                s_tx_cacheq[1] = ptr_word(s_tx_cacheq);
        }
        ((lock_fn)g_osi_funcs_p[22])(g_wifi_global_lock);

        if (cached == 0)
            return 0;

        uint32_t ifx =
            PP_TXDESC_IFX(load32(load_ptr(cached, offsetof(struct net80211_ebuf, txdesc)),
                                 offsetof(struct net80211_txdesc, control)));

        if (config_is_cache_tx_buf_enabled()) {
            uint32_t len22 = load16(cached, offsetof(struct net80211_ebuf, len));
            uint32_t len20 =
                load16(cached, offsetof(struct net80211_ebuf, hdr_len));
            uint32_t first =
                load32(cached, offsetof(struct net80211_ebuf, netstack_buf));

            wifi_log(1, 64, 5,
                     "tx process: alloc static tx buf, pb=%p l=%d hdr=%d data=%d",
                     first, len22 + len20, len20, len22);

            const uint8_t *dest =
                load_ptr(load_ptr(cached, offsetof(struct net80211_ebuf, desc)),
                         offsetof(struct net80211_lldesc, buf));
            void *node = ieee80211_search_node(ifx, dest, &search_result);

            len22 = load16(cached, offsetof(struct net80211_ebuf, len));
            len20 = load16(cached, offsetof(struct net80211_ebuf, hdr_len));
            uint8_t *buffer_info =
                load_ptr(cached, offsetof(struct net80211_ebuf, desc));

            if (node != 0 && is_wapi_alloc_tx_buf(node)) {
                eb = ieee80211_wapi_alloc_tx_buf(
                                                load_ptr(buffer_info,
                                                         offsetof(struct net80211_lldesc, buf)),
                                                len20 + len22);
            } else {
                eb = ic_ebuf_alloc(
                    load32(buffer_info, offsetof(struct net80211_lldesc, buf)),
                    1, len20 + len22);
            }

            if (eb == 0) {
                ((lock_fn)g_osi_funcs_p[21])(g_wifi_global_lock);
                uint32_t next = s_tx_cacheq[0];
                store32(cached, offsetof(struct net80211_ebuf, next), next);
                if (next == 0)
                    s_tx_cacheq[1] = ptr_word(cached + 40);

                void **osi = g_osi_funcs_p;
                void *lock = g_wifi_global_lock;
                s_tx_cacheq[0] = ptr_word(cached);
                ((lock_fn)osi[22])(lock);
                return ESP_ERR_NO_MEM;
            }

            ieee80211_copy_eb_header(eb, cached);
            ieee80211_recycle_cache_eb(cached);

            amsdu_fn amsdu = (amsdu_fn)s_encap_amsdu_func;
            if (amsdu != 0)
                amsdu(&eb);
        } else {
            eb = cached;
        }

        if (load32(load_ptr(eb, offsetof(struct net80211_ebuf, txdesc)),
                   offsetof(struct net80211_txdesc, flags)) & ESF_TXDESC_RAW) {
            ieee80211_output_raw_process(ifx, eb);
            continue;
        }

        const uint8_t *frame =
            load_ptr(load_ptr(eb, offsetof(struct net80211_ebuf, desc)),
                     offsetof(struct net80211_lldesc, buf));
        void *node = ieee80211_search_node(ifx, frame, &search_result);
        if (node == 0) {
            ic_ebuf_recycle_tx(eb);
            continue;
        }

        uint8_t *desc =
            load_ptr(eb, offsetof(struct net80211_ebuf, txdesc));
        uint32_t flags = load32(desc, offsetof(struct net80211_txdesc, flags));
        if ((flags & NET80211_TXDESC_AMSDU) == 0) {
            uint32_t ether_type =
                ((uint32_t)frame[offsetof(struct net80211_ether_header, type)] << 8) |
                frame[offsetof(struct net80211_ether_header, type) + 1];
            if (ether_type == NET80211_ETHERTYPE_EAPOL ||
                ether_type == NET80211_ETHERTYPE_WAI) {
                store32(desc, offsetof(struct net80211_txdesc, flags),
                        flags | NET80211_TXDESC_EAPOL);
                if (ifx == 0) {
                    if (ether_type == NET80211_ETHERTYPE_EAPOL)
                        store32(desc,
                                offsetof(struct net80211_txdesc, cb_mask),
                                NET80211_TX_CB_BIT(NET80211_TX_CB_EAPOL));
                    else if (frame[17] == 12)  /* WAI message type */
                        store32(desc,
                                offsetof(struct net80211_txdesc, cb_mask),
                                NET80211_TX_CB_BIT(NET80211_TX_CB_WAPI));
                }
            }
        }

        uint32_t ac =
            load32(desc, offsetof(struct net80211_txdesc, classification)) &
            15u;
        if (ac == 15u)
            ac = ieee80211_classify(node, eb);

        eb = ieee80211_encap_esfbuf(node, eb, ac);
        if (eb == 0)
            continue;

        if ((load32(node, offsetof(struct net80211_node, flags)) & NET80211_NODE_F_PWR_MGT) &&
            ifx != 0) {
            ieee80211_pwrsave(node, eb);
            store16(g_hmac_cnt, 48, (uint16_t)(load16(g_hmac_cnt, 48) + 1u));
        } else if (at_home) {
            ppTxPkt(eb, 1);
        } else {
            uint8_t *tail =
                load_ptr(&g_ic, offsetof(struct ieee80211com, pending_tx_tail));
            store32(eb, offsetof(struct net80211_ebuf, next), 0);
            store32(tail, 0, ptr_word(eb));
            store32(&g_ic, offsetof(struct ieee80211com, pending_tx_tail),
                    ptr_word(eb + offsetof(struct net80211_ebuf, next)));
        }
    }
}
