/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

extern uint8_t g_hmac_cnt[];
extern uint8_t ccmp[];
extern const uint8_t ieee80211_ethbroadcast[6];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_get_macaddr(uint32_t, uint8_t *);
extern uint8_t *cnx_node_search(const uint8_t *);
extern void cnx_rc_update_rssi(void *, int, uint32_t);
extern void cnx_node_leave(void *);
extern void ic_ebuf_recycle_rx(void *);
extern void ieee80211_rfid_locp_recv(void *, uint32_t, int);
extern uint32_t ieee80211_gettid(void *);
extern void ieee80211_send_deauth_no_bss(void *, const uint8_t *, uint32_t);
extern int ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void *ieee80211_crypto_decap(void *, void *, uint32_t);
extern void ieee80211_node_pwrsave(void *, uint32_t);
extern int ieee80211_ampdu_reorder(void *, void *);
extern void *ieee80211_decap(void *, void *, uint32_t, uint32_t);
extern void *ieee80211_decap_amsdu(void *, void *);
extern void hostap_deliver_data(void *, void *);
extern void hostap_recv_ctl(void *, void *, uint32_t);
extern void hostap_recv_mgmt(void *, void *, uint32_t, int, uint32_t);

/* Use the retail symbols without allowing builtin expansion of these calls. */
extern void *rx_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int rx_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef void (*eapol_rx_fn)(void *, void *, void *, uint32_t);

static uint16_t load16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static void store32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

static uint8_t *loadptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static uint8_t *frame_data(const uint8_t *eb)
{
    return loadptr(loadptr(eb + offsetof(struct net80211_ebuf, desc)) +
                   offsetof(struct net80211_lldesc, buf));
}

static uint32_t header_length(uint8_t fc0, uint8_t fc1)
{
    return ((fc1 & IEEE80211_FC1_DIR_MASK) == IEEE80211_FC1_DIR_DSTODS
                ? 30u : sizeof(struct net80211_frame)) +
           ((fc0 & 0x8cu) == 0x88u ? 2u : 0u) +
           ((fc1 & IEEE80211_FC1_ORDER) != 0u ? 4u : 0u);
}

static uint32_t mac_timer(void)
{
    return *(volatile uint32_t *)(uintptr_t)0x60035000u;
}

/*
 * The supplied listing does not contain the bytes of the four log
 * formats (.LANCHOR73 through .LANCHOR76). The literals at those sites
 * are substitutes; their exact retail log text cannot be recovered
 * from the supplied relocations.
 */
int hostap_input(uint8_t *vap, uint8_t *eb, int rssi, uint32_t rxarg,
                 uint8_t *node)
{
    static const uint8_t esp_oui[3] = {0x18, 0xfe, 0x34};
    uint8_t local_mac[6];
    uint32_t count = load32(g_hmac_cnt + 20);
    uint8_t *meta = loadptr(eb + offsetof(struct net80211_ebuf, data));
    uint8_t *frame;
    const uint8_t *dst;
    const uint8_t *src;
    uint32_t len, dir, subtype, hdrlen;
    uint8_t fc0, fc1;
    int type, check_duplicate;

    store32(g_hmac_cnt + 20, count + 1u);
    len = load32(meta + 44) & 0xfffu;
    if (vap == NULL) {
        type = 255;
        goto recycle;
    }

    wifi_get_macaddr(loadptr((const uint8_t *)&g_ic +
                             offsetof(struct ieee80211com, sta_vif)) != vap,
                     local_mac);
    if ((load32(loadptr(eb + offsetof(struct net80211_ebuf, txdesc))) &
         0x20u) != 0u) {
        frame = frame_data(eb);
        fc1 = frame[offsetof(struct net80211_frame, fc1)];
        dir = fc1 & IEEE80211_FC1_DIR_MASK;
        hdrlen = header_length(
            frame[offsetof(struct net80211_frame, fc0)], fc1);
        subtype = 0x80u;
        goto data_decrypt;
    }

    if (len <= 15u) {
        type = 255;
        goto recycle;
    }
    frame = frame_data(eb);
    fc0 = frame[offsetof(struct net80211_frame, fc0)];
    if ((fc0 & 3u) != 0u) {
        type = 255;
        goto recycle;
    }
    fc1 = frame[offsetof(struct net80211_frame, fc1)];
    type = fc0 & IEEE80211_FC0_TYPE_MASK;
    subtype = fc0 & IEEE80211_FC0_SUBTYPE_MASK;
    dir = fc1 & IEEE80211_FC1_DIR_MASK;

    if ((fc1 & IEEE80211_FC1_PROTECTED) != 0u) {
        if (type == IEEE80211_FC0_TYPE_MGT) {
            if ((fc0 & 0xe0u) != 0xc0u && subtype != 0xa0u)
                goto recycle;
        } else if (type == IEEE80211_FC0_TYPE_DATA) {
            if ((fc0 & 0x70u) == 0x40u)
                frame[offsetof(struct net80211_frame, fc1)] =
                    fc1 & (uint8_t)~IEEE80211_FC1_PROTECTED;
        } else if (type == IEEE80211_FC0_TYPE_CTL) {
            frame[offsetof(struct net80211_frame, fc1)] =
                fc1 & (uint8_t)~IEEE80211_FC1_PROTECTED;
            goto select_address;
        } else {
            goto select_address;
        }
    }

    if (type == IEEE80211_FC0_TYPE_DATA) {
        if (dir != IEEE80211_FC1_DIR_DSTODS)
            goto select_address;
        if ((frame[offsetof(struct net80211_frame, addr1)] & 1u) != 0u) {
            ieee80211_rfid_locp_recv(frame, len - 4u, rssi);
            goto data_drop;
        }
        dst = frame + offsetof(struct net80211_frame, addr1);
        goto lookup;
    }
    if (dir != IEEE80211_FC1_DIR_NODS ||
        type == IEEE80211_FC0_TYPE_CTL) {
        dst = frame + offsetof(struct net80211_frame, addr1);
        goto lookup;
    }

select_address:
    if (dir == IEEE80211_FC1_DIR_NODS) {
        if (len <= 23u)
            goto recycle;
        dst = frame + offsetof(struct net80211_frame, addr3);
    } else {
        dst = frame + offsetof(struct net80211_frame, addr1);
    }

lookup:
    src = frame + offsetof(struct net80211_frame, addr2);
    node = cnx_node_search(src);
    if (node == NULL) {
        if (type == IEEE80211_FC0_TYPE_DATA) {
            uint8_t *bss = cnx_node_search(ieee80211_ethbroadcast);
            if (bss != NULL) {
                wifi_log(1, 4, 4, "use bcast bss, send deauth: reason not authed(%d)", 6u);
                ieee80211_send_deauth_no_bss(bss, src, 6);
            }
            goto recycle;
        }
        if (type == IEEE80211_FC0_TYPE_CTL &&
            ((fc0 & 0xe0u) == IEEE80211_FC0_SUBTYPE_BAR ||
             subtype == IEEE80211_FC0_SUBTYPE_PS_POLL)) {
            uint8_t *bss;
            wifi_log(1, 32, 5, "rx BAR, BA or PS_POLL  from null bss, discard and send deauth\n");
            bss = cnx_node_search(ieee80211_ethbroadcast);
            if (bss != NULL) {
                wifi_log(1, 4, 4, "not bcast bss, send deauth: reason not authed(%d)", 6u);
                ieee80211_send_deauth_no_bss(bss, src, 6);
            }
            goto recycle;
        }
        if (meta[47] != 0u && meta[47] != 245u)
            goto recycle;
        if (rx_memcmp(dst, ieee80211_ethbroadcast, 6) != 0 &&
            rx_memcmp(dst, local_mac, 6) != 0)
            goto recycle;
        node = cnx_node_search(ieee80211_ethbroadcast);
        if (node == NULL)
            goto recycle;
        check_duplicate = 0;
    } else {
        if (meta[47] != 0u && meta[47] != 245u)
            goto recycle;
        if ((frame[offsetof(struct net80211_frame, addr1)] & 1u) == 0u &&
            (load16(node + offsetof(struct net80211_node, max_idle_period)) ==
                 0u ||
             (((frame[offsetof(struct net80211_frame, fc1)] &
                IEEE80211_FC1_PROTECTED) != 0u ||
               node[offsetof(struct net80211_node,
                             max_idle_protected_keepalive)] == 0u) &&
              (type != IEEE80211_FC0_TYPE_CTL ||
               subtype == IEEE80211_FC0_SUBTYPE_PS_POLL)))) {
            uint32_t now = mac_timer();
            uint32_t previous = load32(
                node + offsetof(struct net80211_node, last_rc_update));
            store32(node + offsetof(struct net80211_node, last_rx_time), now);
            if (now - previous > 100000u) {
                cnx_rc_update_rssi(node, rssi, 2);
                store32(node + offsetof(struct net80211_node, last_rc_update),
                        mac_timer());
            }
        }
        if (type != IEEE80211_FC0_TYPE_MGT || subtype != 0xb0u)
            node[offsetof(struct net80211_node, auth_pending)] = 0;
        check_duplicate = 1;
    }

    node[offsetof(struct net80211_node, ant)] =
        (uint8_t)(load32(meta + 28) >> 31);
    if (!(type == IEEE80211_FC0_TYPE_MGT && subtype == 0x40u) &&
        rx_memcmp(dst, local_mac, 6) != 0 &&
        rx_memcmp(dst, ieee80211_ethbroadcast, 6) != 0)
        goto recycle;

    vap[offsetof(struct net80211_vap, last_rx_channel)] = (uint8_t)rxarg;
    if ((fc0 & IEEE80211_FC0_TYPE_CTL) == 0u && subtype != 0x40u) {
        uint32_t tid = ieee80211_gettid(frame);
        uint16_t seq = load16(
            frame + offsetof(struct net80211_frame, seq_ctrl));
        uint8_t *seq_slot;

        if (load32((const uint8_t *)&g_ic +
                   offsetof(struct ieee80211com, mesh_enabled)) != 0u)
            store16(eb + offsetof(struct net80211_ebuf, flags),
                    (uint16_t)(seq >> 4));

        if (type == IEEE80211_FC0_TYPE_MGT) {
            tid = 17;
            if (subtype == 0xd0u) {
                uint32_t body_offset = sizeof(struct net80211_frame);
                const uint8_t *body;
                uint8_t category;

                if ((frame[offsetof(struct net80211_frame, fc1)] &
                     IEEE80211_FC1_PROTECTED) != 0u)
                    body_offset += load32(
                        ccmp + offsetof(struct net80211_cipher, header_len));
                body = frame + body_offset;
                category = body[0];

                if (category == 126u || category == 127u) {
                    if ((int32_t)len < (int32_t)(body_offset + 8u))
                        goto recycle;
                    if (category == 127u &&
                        rx_memcmp(body + 1, esp_oui, 3) == 0)
                        goto dispatch;
                }
            } else if (subtype == 0xb0u &&
                       loadptr(vap + offsetof(struct net80211_vap, nodes)) !=
                           node &&
                       node[offsetof(struct net80211_node, auth_pending)] ==
                           0u) {
                check_duplicate = 0;
            }
        } else if (type == IEEE80211_FC0_TYPE_DATA &&
                   (fc0 & 0xc0u) == 0xc0u) {
            goto dispatch;
        }

        seq_slot = node + offsetof(struct net80211_node, rxseqs) +
                   sizeof(uint16_t) * tid;
        uint8_t *reset_slot = node +
            offsetof(struct net80211_node, rxseq_reset) + tid;
        if (*reset_slot != 0u) {
            *reset_slot = 0;
        } else if (check_duplicate &&
                   (frame[offsetof(struct net80211_frame, fc1)] & 8u) != 0u &&
                   load16(seq_slot) == seq) {
            goto recycle;
        }
        store16(seq_slot, seq);
    }

dispatch:
    rx_memcpy(vap + offsetof(struct net80211_vap, bssid),
              frame + offsetof(struct net80211_frame, addr2), 6);

    if (type == IEEE80211_FC0_TYPE_CTL) {
        store16(g_hmac_cnt + 28, (uint16_t)(load16(g_hmac_cnt + 28) + 1u));
        hostap_recv_ctl(node, eb, subtype);
        goto recycle;
    }

    if (type == IEEE80211_FC0_TYPE_MGT) {
        store16(g_hmac_cnt + 30, (uint16_t)(load16(g_hmac_cnt + 30) + 1u));
        fc1 = frame[offsetof(struct net80211_frame, fc1)];
        hdrlen = header_length(
            frame[offsetof(struct net80211_frame, fc0)], fc1);
        store16(eb + offsetof(struct net80211_ebuf, hdr_len),
                (uint16_t)hdrlen);
        store16(eb + offsetof(struct net80211_ebuf, len),
                (uint16_t)(len - 4u - hdrlen));

        if (dir != IEEE80211_FC1_DIR_NODS ||
            len <= sizeof(struct net80211_frame) - 1u ||
            (frame[offsetof(struct net80211_frame, addr2)] & 1u) != 0u)
            goto recycle;

        if (node[offsetof(struct net80211_node, pmf_enabled)] == 0u &&
            (fc1 & IEEE80211_FC1_PROTECTED) != 0u && subtype != 0xd0u) {
            uint8_t *new_frame;

            if (subtype != 0xb0u ||
                (load32(vap + offsetof(struct net80211_vap, flags)) &
                 NET80211_VAP_F_PRIVACY) == 0u)
                goto recycle;
            if (ieee80211_crypto_decap(node, eb, hdrlen) == NULL)
                goto recycle;
            new_frame = frame_data(eb);
            new_frame[offsetof(struct net80211_frame, fc1)] &=
                (uint8_t)~IEEE80211_FC1_PROTECTED;
        }
        hostap_recv_mgmt(node, eb, subtype, rssi, rxarg);
        goto recycle;
    }

    if (type != IEEE80211_FC0_TYPE_DATA)
        goto recycle;

    store32(g_hmac_cnt + 24, load32(g_hmac_cnt + 24) + 1u);
    fc1 = frame[offsetof(struct net80211_frame, fc1)];
    hdrlen = header_length(frame[offsetof(struct net80211_frame, fc0)], fc1);
    store16(eb + offsetof(struct net80211_ebuf, hdr_len),
            (uint16_t)hdrlen);
    store16(eb + offsetof(struct net80211_ebuf, len),
            (uint16_t)(len - 4u - hdrlen));
    if (len < hdrlen || dir != IEEE80211_FC1_DIR_TODS)
        goto data_drop;
    if (load16(node + offsetof(struct net80211_node, associd)) == 0u) {
        if (loadptr(vap + offsetof(struct net80211_vap, nodes)) == node) {
            ieee80211_send_deauth_no_bss(node, src, 7);
        } else if (ieee80211_send_mgmt(node, 0xa0, 7) != 0) {
            cnx_node_leave(node);
        }
        goto data_drop;
    }
    if (((load32(node + offsetof(struct net80211_node, flags)) ^ fc1) &
         NET80211_NODE_F_PWR_MGT) != 0u)
        ieee80211_node_pwrsave(node, fc1 & NET80211_NODE_F_PWR_MGT);
    if (ieee80211_ampdu_reorder(node, eb) != 0)
        return 8;

data_decrypt:
    {
        void *key = NULL;
        uint8_t qos = 0;
        uint8_t *eth;

        if ((frame[offsetof(struct net80211_frame, fc1)] &
             IEEE80211_FC1_PROTECTED) != 0u) {
            if ((load32(vap + offsetof(struct net80211_vap, flags)) &
                 NET80211_VAP_F_PRIVACY) == 0u)
                goto data_drop;
            if (node == NULL) {
                wifi_log(1, 2048, 1, "%s %d\n",
                         "ieee80211_hostap.c", 1441);
                for (;;) {
                }
            }
            key = ieee80211_crypto_decap(node, eb, hdrlen);
            if (key == NULL)
                goto data_drop;
            frame[offsetof(struct net80211_frame, fc1)] &=
                (uint8_t)~IEEE80211_FC1_PROTECTED;
        } else {
            uint8_t *buf = loadptr(
                eb + offsetof(struct net80211_ebuf, desc));
            store32(buf + offsetof(struct net80211_lldesc, buf),
                    load32(buf + offsetof(struct net80211_lldesc, buf)) +
                        load16(eb +
                               offsetof(struct net80211_ebuf, hdr_len)));
        }

        if (subtype == 0x80u)
            qos = frame[dir == IEEE80211_FC1_DIR_DSTODS
                            ? 30 : sizeof(struct net80211_frame)];

        eb = ieee80211_decap(eb, frame, len, hdrlen);
        if (eb == NULL)
            return 8;
        eth = frame_data(eb);

        if ((load32(node + offsetof(struct net80211_node, flags)) &
             NET80211_NODE_F_CONNECTED) == 0u) {
            if (node[offsetof(struct net80211_node, security_protocol)] == 1u) {
                const uint8_t *wpa;
                eapol_rx_fn receive;

                if (load16(eth +
                           offsetof(struct net80211_ether_header, type)) !=
                    0x8e88u)
                    goto data_drop;
                wpa = loadptr((const uint8_t *)&g_ic +
                              offsetof(struct ieee80211com, wpa_cb));
                if (wpa == NULL)
                    goto data_drop;
                receive = (eapol_rx_fn)(uintptr_t)load32(
                    wpa + offsetof(struct wpa_funcs, wpa_ap_rx_eapol));
                receive(loadptr(vap +
                                offsetof(struct net80211_vap, hostap_priv)),
                        loadptr(node + offsetof(struct net80211_node, wpa_sm)),
                        eth + sizeof(struct net80211_ether_header),
                        (uint32_t)load16(
                            eb + offsetof(struct net80211_ebuf, len)) -
                            sizeof(struct net80211_ether_header));
                goto data_drop;
            }
        } else if (load16(eth +
                          offsetof(struct net80211_ether_header, type)) ==
                   0x8e88u) {
            void *ctx = loadptr(vap +
                                offsetof(struct net80211_vap, hostap_priv));
            if (ctx != NULL) {
                const uint8_t *wpa = loadptr(
                    (const uint8_t *)&g_ic +
                    offsetof(struct ieee80211com, wpa_cb));
                eapol_rx_fn receive;

                if (wpa == NULL)
                    goto data_drop;
                receive = (eapol_rx_fn)(uintptr_t)load32(
                    wpa + offsetof(struct wpa_funcs, wpa_ap_rx_eapol));
                receive(ctx,
                        loadptr(node + offsetof(struct net80211_node, wpa_sm)),
                        eth + sizeof(struct net80211_ether_header),
                        (uint32_t)load16(
                            eb + offsetof(struct net80211_ebuf, len)) -
                            sizeof(struct net80211_ether_header));
                goto data_drop;
            }
        }

        if (key == NULL && g_wifi_nvs->ap_authmode != 0u)
            goto data_drop;
        if ((qos & 0x80u) != 0u) {
            store16(g_hmac_cnt + 38,
                    (uint16_t)(load16(g_hmac_cnt + 38) + 1u));
            eb = ieee80211_decap_amsdu(vap, eb);
            if (eb == NULL)
                return 8;
        }

        hostap_deliver_data(vap, eb);
        return 8;
    }

data_drop:
    type = IEEE80211_FC0_TYPE_DATA;
recycle:
    ic_ebuf_recycle_rx(eb);
    return type;
}
