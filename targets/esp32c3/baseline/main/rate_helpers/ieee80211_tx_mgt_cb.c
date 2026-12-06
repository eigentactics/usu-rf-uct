/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "pp/esf_buf.h"
#include "pp/pp.h"

/* Byte views of g_ic (4-aligned like retail .bss.g_ic) and *g_wifi_nvs. */
extern uint8_t mgt_ic[] __asm__("g_ic") __attribute__((aligned(4)));
extern uint8_t *mgt_wifi_nvs __asm__("g_wifi_nvs");

#define EB(f)  offsetof(struct net80211_ebuf, f)
#define TXD(f) offsetof(struct esf_txdesc, f)
#define IC(f)  offsetof(struct ieee80211com, f)
#define STA_SECURITY(f) (IC(sta_security) + offsetof(struct net80211_sta_security, f))

extern void wifi_log(int, int, int, const char *, ...);
extern int hostap_query_mac_in_list(const uint8_t *, uint32_t);
extern void hostap_del_mac_info_from_list(const uint8_t *, uint32_t);
extern void create_new_bss_for_sa_query_failed_sta(const uint8_t *);
extern void *cnx_node_search(const uint8_t *);
extern void cnx_node_leave(void *);
extern int offchan_in_progress(void);
extern void offchan_send_action_tx_status(uint32_t, uint32_t);
extern void ieee80211_sta_tx_disconnect_cb(void);
extern void ic_clear_data_ifx_tx_queue(uint32_t);
extern void ic_del_key_all(uint32_t, uint32_t);
extern void clear_ic_key(uint32_t);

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

static inline __attribute__((always_inline)) uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static void store_u16(uint8_t *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

/* The TX descriptor's interface bit (PP_TXDESC_IFX, word 4 bit 19): set
   for a frame the SoftAP sent. Not a TX status; that is esf_txdesc.tx_status. */
static uint32_t tx_status_bit(const uint8_t *packet)
{
    return PP_TXDESC_IFX(load_u32(load_ptr(packet + EB(txdesc)) + TXD(word4)));
}

void ieee80211_tx_mgt_cb(uint8_t *packet)
{
    uint8_t *frame = load_ptr(load_ptr(packet + EB(desc)) + offsetof(struct net80211_lldesc, buf));
    unsigned fc = frame[offsetof(struct net80211_frame, fc0)];

    if ((fc & IEEE80211_FC0_TYPE_MASK) != IEEE80211_FC0_TYPE_MGT)
        return;

    unsigned subtype = fc & IEEE80211_FC0_SUBTYPE_MASK;
    /* disassociation (0xa0) or deauthentication (0xc0) */
    int disconnect = ((subtype + 0x60u) & 0xd0u) == 0;
    const uint8_t *peer = frame + offsetof(struct net80211_frame, addr1);

    if (!tx_status_bit(packet))
        goto sta_path;

    if (disconnect) {
        if (load_ptr(mgt_ic + IC(ap_vif)) == NULL)
            return;

        if (subtype == IEEE80211_FC0_SUBTYPE_DEAUTH && hostap_query_mac_in_list(peer, 0))
            hostap_del_mac_info_from_list(peer, 0);

        if ((peer[0] & 1u) != 0) {
            uint8_t *ap = load_ptr(mgt_ic + IC(ap_vif));

            /* every station slot, 1..ap_max_conn (nodes[], then nodes_ext[]) */
            for (unsigned i = 1; i <= mgt_wifi_nvs[offsetof(struct wifi_nvs, ap_max_conn)]; ++i) {
                unsigned offset = offsetof(struct net80211_vap, nodes[1]) + sizeof(void *) * (i - 1u);
                if (i > NET80211_AP_NODE_SLOTS - 1u)
                    offset += offsetof(struct net80211_vap, nodes_ext) -
                              offsetof(struct net80211_vap, nodes[NET80211_AP_NODE_SLOTS]);
                void *node = load_ptr(ap + offset);
                if (node != NULL)
                    cnx_node_leave(node);
            }
        } else {
            void *node = cnx_node_search(peer);
            if (node != NULL)
                cnx_node_leave(node);
        }

        if (subtype == IEEE80211_FC0_SUBTYPE_DISASSOC && hostap_query_mac_in_list(peer, 1)) {
            create_new_bss_for_sa_query_failed_sta(peer);
            hostap_del_mac_info_from_list(peer, 1);
        }

        if (!tx_status_bit(packet))
            goto sta_path;
    }

    if (subtype == IEEE80211_FC0_SUBTYPE_AUTH) {
        if (hostap_query_mac_in_list(peer, 2))
            hostap_del_mac_info_from_list(peer, 2);
    } else if ((fc & 0xd0u) == IEEE80211_FC0_SUBTYPE_ASSOC_RESP) {  /* (re)association response */
        if (hostap_query_mac_in_list(peer, 3))
            hostap_del_mac_info_from_list(peer, 3);
    } else {
        goto offchannel;
    }

    if (tx_status_bit(packet))
        goto offchannel;

sta_path:
    {
        uint8_t *sta = load_ptr(mgt_ic + IC(sta_vif));
        const unsigned status_off = offsetof(struct net80211_vap, connect_status);

        /* connect status 6: not otherwise identified */
        if ((sta == NULL || sta[status_off] == 6) && disconnect) {
            ic_clear_data_ifx_tx_queue(NET80211_IFACE_STA);

            if (load_u16(mgt_ic + STA_SECURITY(pmf_config)) != 0) {
                sta = load_ptr(mgt_ic + IC(sta_vif));
                store_u16(mgt_ic + STA_SECURITY(pmf_config), 0);
                mgt_ic[STA_SECURITY(mgmt_group_cipher)] = 0;

                if (sta != NULL) {
                    wifi_log(1, 4, 4, "connect status %d -> %d", (int)sta[status_off], 0);
                    load_ptr(mgt_ic + IC(sta_vif))[status_off] = 0;
                }

                ic_del_key_all(NET80211_IFACE_STA, load_u32(mgt_ic + IC(mt_key_mask)));
                clear_ic_key(4);
                clear_ic_key(0);
                clear_ic_key(1);
            }
        }
    }

offchannel:
    if (offchan_in_progress() && subtype == IEEE80211_FC0_SUBTYPE_ACTION) {
        const uint8_t *status = load_ptr(packet + EB(txdesc));
        uint32_t result = status[TXD(tx_status)] != 1;
        uint32_t bit = PP_TXDESC_IFX(load_u32(status + TXD(word4)));
        offchan_send_action_tx_status(bit, result);
    }

    if (!tx_status_bit(packet) && disconnect)
        ieee80211_sta_tx_disconnect_cb();
}
