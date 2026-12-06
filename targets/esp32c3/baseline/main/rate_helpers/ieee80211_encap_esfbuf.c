/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "core/wifi_menuconfig.h"
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/output.h"
#include "net80211/vap.h"
#include "pp/esf_buf.h"
#include "pp/pp.h"

/* g_ic as 4-aligned bytes: retail .bss.g_ic is 4-aligned, and the word
   accesses below depend on GCC knowing it. */
extern uint8_t encap_ic[] __asm__("g_ic") __attribute__((aligned(4)));
extern uint8_t g_mesh_is_root;
extern uint32_t mesh_topology_word __asm__("g_mesh_topology");
extern const uint8_t ieee80211_ethbroadcast[6];

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void *ieee80211_crypto_encap(void *, void *);
extern void ieee80211_align_eb(void *, uint32_t);
extern void ic_ebuf_recycle_tx(void *);
extern int ieee80211_ampdu_enable(void *, uint8_t);
extern int ieee80211_ampdu_request(void *, uint8_t);
extern void ieee80211_set_tx_desc(void *, void *, uint32_t, uint32_t, uint32_t);
extern void ieee80211_set_tx_pti(void *, uint32_t);

/* Keep these as calls, including when their lengths are compile-time constants. */
extern void *encap_copy(void *, const void *, size_t) __asm__("memcpy");
extern int encap_compare(const void *, const void *, size_t) __asm__("memcmp");

static inline __attribute__((always_inline)) uint16_t read16(const uint8_t *p)
{
    uint16_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) uint32_t read32(const uint8_t *p)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) void write16(uint8_t *p, uint16_t value)
{
    uint16_t stored = value;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

static inline __attribute__((always_inline)) void write32(uint8_t *p, uint32_t value)
{
    uint32_t stored = value;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

static inline __attribute__((always_inline)) uint8_t *read_ptr(const uint8_t *p)
{
    uint8_t *value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) void write_ptr(uint8_t *p, const uint8_t *value)
{
    const uint8_t *stored = value;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

#define EB(f)   offsetof(struct net80211_ebuf, f)
#define TXD(f)  offsetof(struct net80211_txdesc, f)
#define LLD(f)  offsetof(struct net80211_lldesc, f)
#define NODE(f) offsetof(struct net80211_node, f)
#define VAP(f)  offsetof(struct net80211_vap, f)
#define IC(f)   offsetof(struct ieee80211com, f)
#define WH(f)   offsetof(struct net80211_frame, f)
#define ETH(f)  offsetof(struct net80211_ether_header, f)

/* RV32 address arithmetic, including signed deltas represented modulo 2^32. */
static inline uint8_t *addr_add(uint8_t *base, uint32_t delta)
{
    return (uint8_t *)((uintptr_t)base + delta);
}

__attribute__((section(".wifi0iram.20")))
void *ieee80211_encap_esfbuf(uint8_t *node, uint8_t *eb, int tid)
{
    uint8_t local_mac[6];
    uint8_t eth[14];
    unsigned ac;

    if (tid == 0 || tid == 3)
        ac = 2;
    else if (tid <= 2)
        ac = 3;
    else
        ac = tid < 6;

    uint8_t *iface = node ? read_ptr(node) : NULL;
    if (!iface) {
        wifi_log(1, 0x800, 1, "%s %d\n",
                 "ieee80211_output.c", 0x802);
        for (;;)
            ;
    }

    wifi_get_macaddr(read_ptr(encap_ic + IC(sta_vif)) != iface, local_mac);

    uint8_t *buf = read_ptr(eb + EB(desc));
    uint8_t *data = read_ptr(buf + LLD(buf));
    encap_copy(eth, data, sizeof eth);

    uint8_t *tx = read_ptr(eb + EB(txdesc));
    uint16_t eth_type = read16(data + ETH(type));
    uint32_t flags = read32(tx);
    int amsdu = (flags & NET80211_TXDESC_AMSDU) != 0;
    uint8_t dst_first = data[0];

    if (!amsdu) {
        write_ptr(buf + LLD(buf), data + sizeof(struct net80211_ether_header));
        write16(eb + EB(len), (uint16_t)(read16(eb + EB(len)) - sizeof(struct net80211_ether_header)));
    }

    if (read32(iface + VAP(iface)) == NET80211_IFACE_AP && (dst_first & 1u))
        write32(tx, flags | ESF_TXDESC_GROUP_ADDR);

    uint32_t node_flags = read32(node + NODE(flags));
    flags = read32(tx);
    int qos = (node_flags & NET80211_NODE_F_QOS) && !(flags & ESF_TXDESC_GROUP_ADDR);
    uint16_t hdr_len = qos ? sizeof(struct net80211_frame) + IEEE80211_QOS_CTRL_LEN
                           : sizeof(struct net80211_frame);
    if (!qos)
        ac = 0;
    write16(eb + EB(hdr_len), hdr_len);

    uint32_t mesh = read32(encap_ic + IC(mesh_enabled));
    if (!amsdu) {
        uint8_t *llc = read_ptr(buf + LLD(buf)) - NET80211_LLC_SNAP_LEN;
        write_ptr(buf + LLD(buf), llc);
        write16(eb + EB(len), (uint16_t)(read16(eb + EB(len)) + NET80211_LLC_SNAP_LEN));
        llc[1] = NET80211_LLC_DSAP_SNAP;
        llc[0] = NET80211_LLC_DSAP_SNAP;
        llc[2] = NET80211_LLC_CTRL_UI;
        /* ebuf flags bit 16: a mesh frame (ieee80211_output_do sets it for
           tx_mode 1; ieee80211_copy_eb_header copies it). The OUI below is
           the ESP-WIFI-MESH one. */
        int mesh_llc = mesh && (read32(eb + EB(flags)) & 0x10000u);
        llc[6] = (uint8_t)eth_type;
        llc[3] = mesh_llc ? 0x18 : 0;
        llc[4] = mesh_llc ? 0xfe : 0;
        llc[5] = mesh_llc ? 0x34 : 0;
        llc[7] = (uint8_t)(eth_type >> 8);
    }

    uint32_t mesh_extra = mesh ? read16(eb + EB(len)) : 0;
    uint8_t *key = NULL;
    if ((read32(iface + VAP(flags)) & NET80211_VAP_F_PRIVACY) &&
        ((node[NODE(security_protocol)] == NET80211_SECURITY_PROTOCOL_WPA &&
          (flags & NET80211_TXDESC_EAPOL)) ||
         (node_flags & NET80211_NODE_F_CONNECTED)))
        key = ieee80211_crypto_encap(node, eb);

    /* Bytes ieee80211_crypto_encap() added (the security header). */
    if (read32(encap_ic + IC(mesh_enabled)))
        mesh_extra = (uint32_t)read16(eb + EB(len)) - mesh_extra;

    ieee80211_align_eb(eb, hdr_len);
    uint8_t *wh = read_ptr(read_ptr(eb + EB(desc)) + LLD(buf));
    wh[WH(fc0)] = IEEE80211_FC0_TYPE_DATA;
    uint32_t mode = read32(iface + VAP(iface));
    write16(wh + WH(duration), 0);

    if (mode == NET80211_IFACE_STA) {
        wh[WH(fc1)] = IEEE80211_FC1_DIR_TODS;
        encap_copy(wh + WH(addr1), node + NODE(macaddr), 6);
        encap_copy(wh + WH(addr2), eth + ETH(src), 6);
        encap_copy(wh + WH(addr3), eth + ETH(dst), 6);
    } else if (mode == NET80211_IFACE_AP) {
        wh[WH(fc1)] = IEEE80211_FC1_DIR_FROMDS;
        encap_copy(wh + WH(addr1), eth + ETH(dst), 6);
        encap_copy(wh + WH(addr2), local_mac, 6);
        encap_copy(wh + WH(addr3), eth + ETH(src), 6);
    } else {
        ic_ebuf_recycle_tx(eb);
        return NULL;
    }

    uint8_t tid8 = (uint8_t)tid;
    if (qos) {
        uint8_t *qos_ctrl = wh + sizeof(struct net80211_frame);
        qos_ctrl[0] = tid8 & IEEE80211_QOS_TID_MASK;
        if (node[NODE(wme_ac_params) + ac * sizeof(struct net80211_wme_ac_params) +
                 offsetof(struct net80211_wme_ac_params, noack_policy)])
            qos_ctrl[0] |= IEEE80211_QOS_ACKPOLICY_NOACK;
        qos_ctrl[1] = 0;
        wh[WH(fc0)] = IEEE80211_FC0_TYPE_DATA | IEEE80211_FC0_SUBTYPE_QOS_DATA;

        tx = read_ptr(eb + EB(txdesc));
        if (read32(tx) & NET80211_TXDESC_AMSDU)
            qos_ctrl[0] |= IEEE80211_QOS_AMSDU_PRESENT;

        tx = read_ptr(eb + EB(txdesc));
        flags = read32(tx);
        if (ac && !(flags & (NET80211_TXDESC_BIT25 | ESF_TXDESC_GROUP_ADDR)) &&
            (read32(node + NODE(flags)) & IEEE80211_NODE_AMPDU_TX) &&
            (read32(iface + VAP(flags_ht)) & IEEE80211_FHT_AMPDU_TX)) {
            uint8_t *ba = read_ptr(addr_add(node, NODE(tx_ampdu) + sizeof(void *) * (uint32_t)tid));
            if (!read32(encap_ic + IC(mesh_enabled)) || g_mesh_is_root) {
                uint16_t ba_flags = ba ? read16(ba + offsetof(struct ieee80211_tx_ampdu, txa_flags)) : 0;
                if (ba_flags & IEEE80211_AGGR_RUNNING) {
                    if ((node[NODE(tx_ampdu_active)] >> ((uint32_t)tid & 31u)) & 1u) {
                        /* Send it in the A-MPDU: an 8-byte prefix ahead of
                           the 802.11 header (struct pp_tx_prefix). */
                        write32(tx, flags | ESF_TXDESC_PREFIXED);
                        buf = read_ptr(eb + EB(desc));
                        write_ptr(buf + LLD(buf), read_ptr(buf + LLD(buf)) - sizeof(struct pp_tx_prefix));
                        write16(eb + EB(hdr_len), (uint16_t)(read16(eb + EB(hdr_len)) + sizeof(struct pp_tx_prefix)));
                        uint32_t word = read32(buf + LLD(ctrl));
                        uint32_t len = (((word >> LLDESC_LENGTH_S) & LLDESC_SIZE_M) +
                                        sizeof(struct pp_tx_prefix)) & LLDESC_SIZE_M;
                        write32(buf + LLD(ctrl), (word & ~LLDESC_LENGTH_M) | (len << LLDESC_LENGTH_S));
                        /* ebuf +0x1b: the session's BA window size. */
                        eb[EB(reserved_1a) + 1] =
                            (uint8_t)read16(ba + offsetof(struct ieee80211_tx_ampdu, txa_wnd));
                    }
                } else if (!(ba_flags & (IEEE80211_AGGR_XCHGPEND | IEEE80211_AGGR_RUNNING |
                                         IEEE80211_AGGR_NAK)) &&
                           ieee80211_ampdu_enable(node, tid8) &&
                           read32((const uint8_t *)&g_wifi_menuconfig.ampdu_tx_enable)) {
                    (void)ieee80211_ampdu_request(node, tid8);
                }
            }
        }
    }

    uint8_t *seqp = addr_add(node, NODE(txseqs) + sizeof(uint16_t) * (uint32_t)tid);
    uint16_t seq = read16(seqp);
    write16(seqp, (uint16_t)(seq + 1));
    write16(eb + EB(flags), seq);   /* ebuf flags low half: the sequence number */
    write16(wh + WH(seq_ctrl), (uint16_t)((uint32_t)seq << IEEE80211_SEQ_SEQ_SHIFT));

    tx = read_ptr(eb + EB(txdesc));
    uint32_t cipher = 0;
    if (key) {
        wh[WH(fc1)] |= IEEE80211_FC1_PROTECTED;
        flags = read32(tx);
        uint8_t *key_iface = read_ptr(encap_ic + IC(ap_vif));
        write32(tx, flags | NET80211_TXDESC_ENCRYPT);
        /* control byte 0: the key's hardware slot (key byte 0), bit 6 for
           a SoftAP key */
        tx[TXD(control)] = (uint8_t)(key[0] | (iface == key_iface ? 0x40u : 0));
        cipher = read32(read_ptr(key + offsetof(struct net80211_key, cipher)) +
                        offsetof(struct net80211_cipher, id)) & 15u;
    }
    write32(tx + TXD(control), (read32(tx + TXD(control)) & ~PP_TXDESC_CIPHER_MASK) |
                               PP_TXDESC_CIPHER(cipher));

    ieee80211_set_tx_desc(node, eb, tid8, 8, 0);
    ieee80211_set_tx_pti(eb, 10u + ac);

    if (iface == read_ptr(encap_ic + IC(ap_vif))) {
        tx = read_ptr(eb + EB(txdesc));
        write32(tx + TXD(cb_mask), read32(tx + TXD(cb_mask)) | NET80211_TX_CB_BIT(NET80211_TX_CB_HOSTAP_PS));
    }

    if (!read32(encap_ic + IC(mesh_enabled)) || !(read32(eb + EB(flags)) & 0x10000u))
        return eb;

    buf = read_ptr(eb + EB(desc));
    hdr_len = read16(eb + EB(hdr_len));
    eb[EB(reserved_20)] = (uint8_t)mesh_extra;  /* ebuf +0x20: security header bytes */
    uint8_t *mh = addr_add(read_ptr(buf + LLD(buf)), hdr_len + NET80211_LLC_SNAP_LEN + mesh_extra);
    uint32_t mesh_hdr_len = mesh_topology_word ? 33u : 28u;
    uint32_t control = read32(mh + 4);
    int special = 0;

    if ((control & 0x09000000u) == 0x01000000u &&
        (!(mh[8] & 1u) || (mh[0] & 0x20u)) &&
        encap_compare(ieee80211_ethbroadcast, mh + 8, 6) != 0) {
        special = 1;
        if (read32(iface + VAP(iface)) == NET80211_IFACE_AP)
            write32(read_ptr(eb + EB(txdesc)) + TXD(cb_mask),
                    NET80211_TX_CB_BIT(NET80211_TX_CB_HOSTAP_DATA));
    }

    if (control & 0x0000c000u)
        return eb;

    if (!special) {
        if (!((control & 0x01000000u) &&
              (uint32_t)mh[1] * 4u - mesh_hdr_len > 3u) &&
            !((control & 0x00800000u) &&
              (uint32_t)mh[1] * 4u - mesh_hdr_len > 2u))
            return eb;
        if (mh[mesh_hdr_len] != 4)
            return eb;
    }

    tx = read_ptr(eb + EB(txdesc));
    write32(tx + TXD(cb_mask), read32(tx + TXD(cb_mask)) | NET80211_TX_CB_BIT(NET80211_TX_CB_MESH));
    return eb;
}
