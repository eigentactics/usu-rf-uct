/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/offchan.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern uint8_t g_mt[];
extern void *g_wifi_global_lock;
extern const uint8_t ieee80211_ethbroadcast[6];
extern uint8_t offchan_tx_progress_in;
extern uint16_t s_global_offchan_seq;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void chm_cancel_op(void);
extern int ieee80211_sta_is_connected(void);
extern uint8_t *mt_get_peer_info(uint8_t *);
extern int ieee80211_construct_action_vendor_spec(
    uint32_t, uint8_t *, uint8_t *, uint32_t, uint32_t, uint32_t, void **);
extern int wifi_get_macaddr(uint32_t, uint8_t *);
extern struct net80211_node *cnx_node_search(const uint8_t *);
extern struct net80211_ebuf *ieee80211_get_robustmgtframe(
    uint8_t **, uint32_t, uint32_t, struct net80211_node *);
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t, uint32_t);
extern void ieee80211_set_tx_desc(
    struct net80211_node *, struct net80211_ebuf *, uint32_t, uint32_t, uint32_t);
extern void ieee80211_setup_robust_mgmtframe(struct net80211_node *, struct net80211_ebuf *);
extern void ieee80211_post_hmac_tx(void *);

/* Use the external symbols even when the copy size is a compile-time constant. */
extern void *txop_copy(void *, const void *, size_t) __asm__("memcpy");
extern int txop_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t txop_u16 __attribute__((__may_alias__));
typedef uint32_t txop_u32 __attribute__((__may_alias__));
typedef void (*txop_osi_fn)(void *);

static inline uint8_t read8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t read16(const void *p)
{
    return *(const volatile txop_u16 *)p;
}

static inline uint32_t read32(const void *p)
{
    return *(const volatile txop_u32 *)p;
}

static inline uint8_t *read_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)read32(p);
}

static inline void write8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline void write16(void *p, uint16_t value)
{
    *(volatile txop_u16 *)p = value;
}

static inline void write32(void *p, uint32_t value)
{
    *(volatile txop_u32 *)p = value;
}

/* The retail code reloads each OS adapter slot as a volatile word. */
#define OSI_SLOT(field) \
    ((txop_osi_fn)(uintptr_t)read32(&g_osi_funcs_p->field))

static inline void wifi_global_lock(void)
{
    OSI_SLOT(_mutex_lock)(g_wifi_global_lock);
}

static inline void wifi_global_unlock(void)
{
    OSI_SLOT(_mutex_unlock)(g_wifi_global_lock);
}

/*
 * Action categories sent unprotected besides Vendor Specific (127): the
 * set bits of this mask, Public (4) among them.
 */
#define UNPROTECTED_CATEGORY_MASK UINT32_C(0x708890)

/* Frame Control of a management Action frame. */
#define ACTION_FRAME_FC 0x00d0u

/*
 * Build and queue the frame of an off-channel action TX request: an ESP-NOW
 * vendor action (OFFCHAN_TRIGGER_ESPNOW) or the caller's action body, sent
 * protected when the peer negotiated PMF and the category is robust.
 */
void offchan_txop_start(struct offchan_action_tx_req *req)
{
    void *out = NULL;
    struct net80211_vap *sta = (struct net80211_vap *)read_ptr(&g_ic.sta_vif);

    if (sta != NULL) {
        if (read8(&sta->probe_recovery) != 0) {
            wifi_log(1, 2, 2, "OFFCHAN-Tx: probe recovery in progress, cancelling operation");
            goto cancel;
        }
        if (read32(&sta->bss) != 0 && ieee80211_sta_is_connected() != 0)
            OSI_SLOT(_timer_disarm)(sta->beacon_timer);
    }

    if (g_offchan_ctx.trigger == OFFCHAN_TRIGGER_ESPNOW) {
        uint8_t *peer = mt_get_peer_info(req->dest_mac);
        if (peer == NULL) {
            wifi_log(1, 2, 1, "ActTx: Could not find the espnow peer!");
            goto cancel;
        }

        uint32_t mt_enabled = read32(g_mt + 52) != 0;
        uint32_t peer_value = read32(peer + 24);
        uint32_t length = read16(&req->data_len);
        uint32_t iface = read8(peer + 9);
        int result = ieee80211_construct_action_vendor_spec(
            iface, peer + 10, req->data, length, mt_enabled, peer_value, &out);

        if (out != NULL) {
            struct net80211_txdesc *txdesc = (struct net80211_txdesc *)
                read_ptr(&((struct net80211_ebuf *)out)->txdesc);
            write32(&txdesc->flags, read32(&txdesc->flags) | UINT32_C(0x00010000));
        }
        if (result != 0)
            goto cancel;
    } else {
        _Alignas(4) uint8_t mac[6];
        _Alignas(4) const uint8_t zero_mac[6] = {0};
        struct net80211_node *node;
        struct net80211_key *security_ctx = NULL;
        uint8_t *body;
        struct net80211_ebuf *buf;
        int robust = 0;
        uint32_t iface = read8(&req->ifx);

        (void)wifi_get_macaddr(iface, mac);
        wifi_global_lock();

        if (iface == WIFI_IF_STA) {
            sta = (struct net80211_vap *)read_ptr(&g_ic.sta_vif);
            if (sta == NULL)
                goto unlock_cancel;
            node = (struct net80211_node *)read_ptr(&sta->bss);
            if (node == NULL || txop_compare(node->macaddr, req->dest_mac, 6) != 0)
                node = (struct net80211_node *)read_ptr(&sta->bcast_node);
        } else if (iface == WIFI_IF_AP && read32(&g_ic.ap_vif) != 0) {
            node = cnx_node_search(req->dest_mac);
            if (node == NULL) {
                struct net80211_vap *ap = (struct net80211_vap *)read_ptr(&g_ic.ap_vif);
                node = (struct net80211_node *)read_ptr(&ap->nodes[0]);
            }
        } else {
            goto unlock_cancel;
        }

        /* Protect unicast robust action frames to a PMF peer. */
        if (read32(&req->data_len) != 0 && node != NULL &&
            read8(&node->pmf_enabled) != 0 && (read8(&req->dest_mac[0]) & 1u) == 0) {
            unsigned category = read8(&req->data[0]);
            int excluded = category == IEEE80211_ACTION_CAT_VENDOR ||
                (category >= IEEE80211_ACTION_CAT_PUBLIC && category <= 22 &&
                 ((UNPROTECTED_CATEGORY_MASK >> category) & 1u) != 0);

            if (!excluded && txop_compare(node->macaddr, req->dest_mac, 6) == 0) {
                robust = 1;
                security_ctx = (struct net80211_key *)read_ptr(&g_ic.keys[read8(&node->key_index)]);
            }
        }

        wifi_global_unlock();

        uint32_t length = read32(&req->data_len);
        if (robust && security_ctx != NULL && read32(&security_ctx->cipher) != 0)
            buf = ieee80211_get_robustmgtframe(&body, 24, length, node);
        else
            buf = ieee80211_getmgtframe(&body, 24, length);

        if (buf == NULL) {
            wifi_log(1, 2, 1, "ActTx: Could not allocate tx frame to tx buffer!");
            goto cancel;
        }

        if (robust && security_ctx != NULL && read32(&security_ctx->cipher) != 0) {
            struct net80211_txdesc *txdesc = (struct net80211_txdesc *)read_ptr(&buf->txdesc);
            write32(&txdesc->flags, read32(&txdesc->flags) | 1u);
        }

        length = read32(&req->data_len);
        write16(&buf->hdr_len, sizeof(struct net80211_frame));
        if (length != 0)
            txop_copy(body, req->data, length);
        write16(&buf->len, (uint16_t)read32(&req->data_len));

        uint32_t tx_flags = (read8(&req->dest_mac[0]) & 1u) ? 0x14012u : 0x14010u;
        if (read8(&req->no_ack) != 0)
            tx_flags |= 0x400u;
        ieee80211_set_tx_desc(node, buf, 7, tx_flags, 0);

        uint32_t meta_flags = read32(read_ptr(&buf->txdesc));
        struct net80211_lldesc *desc = (struct net80211_lldesc *)read_ptr(&buf->desc);
        uint8_t *hdr = read_ptr(&desc->buf);
        if ((meta_flags & UINT32_C(0x00040000)) != 0)
            hdr += 8;

        struct net80211_frame *wh = (struct net80211_frame *)hdr;
        write16(wh, ACTION_FRAME_FC);
        write16(&wh->duration, 0);
        txop_copy(wh->addr1, req->dest_mac, 6);
        txop_copy(wh->addr2, mac, 6);
        const uint8_t *addr3 = req->bssid;
        if (txop_compare(addr3, zero_mac, 6) == 0)
            addr3 = ieee80211_ethbroadcast;
        txop_copy(wh->addr3, addr3, 6);

        if (robust && security_ctx != NULL && read32(&security_ctx->cipher) != 0) {
            write8(&wh->fc1, IEEE80211_FC1_PROTECTED);
            ieee80211_setup_robust_mgmtframe(node, buf);
        }

        desc = (struct net80211_lldesc *)read_ptr(&buf->desc);
        uint32_t hdr_len = read16(&buf->hdr_len);
        uint32_t body_len = read16(&buf->len);
        uint32_t desc_len = ((hdr_len + body_len) & LLDESC_SIZE_M) << LLDESC_LENGTH_S;

        write32(&desc->ctrl, read32(&desc->ctrl) | LLDESC_OWNER);
        write32(&desc->ctrl, read32(&desc->ctrl) | LLDESC_EOF);
        write32(&desc->ctrl, read32(&desc->ctrl) & ~LLDESC_SOSF);
        write32(&desc->ctrl, (read32(&desc->ctrl) & ~LLDESC_LENGTH_M) | desc_len);
        write32(&((struct net80211_txdesc *)read_ptr(&buf->txdesc))->duration, 4);

        uint16_t seq;
        if (node != NULL) {
            seq = read16(&node->txseqs[IEEE80211_NONQOS_TID]);
            write16(&node->txseqs[IEEE80211_NONQOS_TID], (uint16_t)(seq + 1u));
        } else {
            seq = read16(&s_global_offchan_seq);
            write16(&s_global_offchan_seq, (uint16_t)(seq + 1u));
        }
        write16(&wh->seq_ctrl, (uint16_t)((uint32_t)seq << 4));
        out = buf;
    }

    write8(&offchan_tx_progress_in, 1);
    wifi_global_lock();
    ieee80211_post_hmac_tx(out);
    wifi_global_unlock();
    return;

unlock_cancel:
    wifi_global_unlock();
cancel:
    chm_cancel_op();
}
