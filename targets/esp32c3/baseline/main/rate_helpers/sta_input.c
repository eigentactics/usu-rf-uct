/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

extern uint8_t g_hmac_cnt[];
/* Unsized views preserve the retail-like -Os instruction schedule. */
extern uint8_t sta_input_scan_bytes[] __asm__("gScanStruct");
extern void **sta_input_osi_slots __asm__("g_osi_funcs_p");
extern void *mesh_rxcb;
extern void *sta_rxcb;

/* The relocations address the mesh table itself, not a pointer to it. */
extern void *esp_mesh_quick_funcs[];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ic_ebuf_recycle_rx(struct net80211_ebuf *);
extern int check_bss_queue(void *);
extern uint8_t ieee80211_gettid(void *);
extern int ieee80211_ampdu_reorder(void *, void *);
extern void *ieee80211_crypto_decap(void *, void *, uint32_t);
extern void *ieee80211_decap(void *, void *, uint32_t, uint32_t);
extern void *ieee80211_decap_amsdu(void *, void *);
extern int sta_rx_eapol(void *, void *, void *);
extern void pm_hmac_rx_data_process(void *, uint32_t);
extern int sta_bip_check(void *);
extern void sta_recv_ctl(void *, void *, uint32_t);
extern void sta_recv_mgmt(void *, void *, uint32_t, int32_t, uint32_t);

typedef uint32_t (*mesh_interval_fn)(void);
typedef uint32_t (*mesh_peer_fn)(const uint8_t *, uint32_t, uint32_t);
typedef void (*timer_arm_fn)(void *, uint32_t, uint32_t);
typedef void (*mesh_rx_fn)(uint32_t, void *, uint32_t, void *, uint32_t);
typedef void (*sta_rx_fn)(void *, uint32_t, void *);

#define OSI_SLOT(member) \
    sta_input_osi_slots[offsetof(struct wifi_osi_funcs, member) / \
                        sizeof(void *)]
#define SCAN_ADDR(member) \
    (sta_input_scan_bytes + offsetof(struct net80211_scan, member))

static inline uint16_t load16(const void *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof v);
    return v;
}

static inline uint32_t load32(const void *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof v);
    return v;
}

static inline void store16(void *p, uint16_t v)
{
    memcpy(p, &v, sizeof v);
}

static inline void store32(void *p, uint32_t v)
{
    memcpy(p, &v, sizeof v);
}

static inline uint8_t *loadptr(const void *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static inline uint8_t *frame_data(const struct net80211_ebuf *buf)
{
    return loadptr(loadptr((const uint8_t *)buf +
                           offsetof(struct net80211_ebuf, desc)) +
                   offsetof(struct net80211_lldesc, buf));
}

static inline uint32_t header_length(const uint8_t *frame)
{
    uint8_t fc1 = frame[offsetof(struct net80211_frame, fc1)];
    uint32_t n = ((fc1 & IEEE80211_FC1_DIR_MASK) ==
                  IEEE80211_FC1_DIR_DSTODS) ? 30u :
                                             sizeof(struct net80211_frame);

    if ((frame[offsetof(struct net80211_frame, fc0)] &
         (IEEE80211_FC0_TYPE_MASK | IEEE80211_FC0_SUBTYPE_QOS_DATA)) ==
        (IEEE80211_FC0_TYPE_DATA | IEEE80211_FC0_SUBTYPE_QOS_DATA))
        n += 2u;
    if (fc1 & IEEE80211_FC1_ORDER)
        n += 4u;
    return n;
}

int sta_input(uint8_t *sta, struct net80211_ebuf *buf,
              uint32_t rssi, uint32_t channel)
{
    static const uint8_t espnow_oui[3] = {0x18, 0xfe, 0x34};
    uint8_t *buf_bytes = (uint8_t *)buf;
    uint8_t *meta = loadptr(buf_bytes +
                            offsetof(struct net80211_ebuf, data));
    uint32_t length = load32(meta + 44) & 0xfffu;
    uint8_t *node;
    uint8_t *frame;
    uint32_t kind = 255;
    uint32_t subtype;
    uint32_t direction;
    uint32_t hlen;
    int same_address = 0;
    void *crypto_key = NULL;

    store32(g_hmac_cnt, load32(g_hmac_cnt) + 1u);
    if (sta == NULL)
        goto recycle;

    node = loadptr(sta + offsetof(struct net80211_vap, bss));
    if (node == NULL)
        node = loadptr(sta + offsetof(struct net80211_vap, bcast_node));
    if (node == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_sta.c", 1067u);
        for (;;)
            ;
    }

    node[offsetof(struct net80211_node, ant)] =
        (uint8_t)(load32(meta + 28) >> 31);
    if (load32(loadptr(buf_bytes +
                       offsetof(struct net80211_ebuf, txdesc))) & 0x20u) {
        frame = frame_data(buf);
        direction = frame[offsetof(struct net80211_frame, fc1)] &
                    IEEE80211_FC1_DIR_MASK;
        hlen = header_length(frame);
        subtype = IEEE80211_FC0_SUBTYPE_QOS_DATA;
        goto data_decap;
    }

    if (length <= 15u)
        goto recycle;
    frame = frame_data(buf);

    uint8_t fc0 = frame[offsetof(struct net80211_frame, fc0)];
    if (fc0 & IEEE80211_FC0_VERSION_MASK)
        goto recycle;

    uint8_t fc1 = frame[offsetof(struct net80211_frame, fc1)];
    kind = fc0 & IEEE80211_FC0_TYPE_MASK;
    subtype = fc0 & IEEE80211_FC0_SUBTYPE_MASK;
    direction = fc1 & IEEE80211_FC1_DIR_MASK;

    if (fc1 & IEEE80211_FC1_PROTECTED) {
        if (kind == IEEE80211_FC0_TYPE_MGT &&
            (fc0 & 0xe0u) != IEEE80211_FC0_SUBTYPE_DEAUTH &&
            subtype != IEEE80211_FC0_SUBTYPE_DISASSOC)
            goto recycle;
        if (kind == IEEE80211_FC0_TYPE_DATA &&
            (fc0 & 0x70u) == 0x40u)
            frame[offsetof(struct net80211_frame, fc1)] =
                (uint8_t)(fc1 & ~IEEE80211_FC1_PROTECTED);
    }

    if (direction == IEEE80211_FC1_DIR_FROMDS)
        same_address = memcmp(
            frame + offsetof(struct net80211_frame, addr1),
            frame + offsetof(struct net80211_frame, addr3), 6) == 0;

    if (load32((const uint8_t *)&g_ic +
               offsetof(struct ieee80211com, mesh_enabled)) != 0 &&
        kind == IEEE80211_FC0_TYPE_MGT &&
        subtype == IEEE80211_FC0_SUBTYPE_BEACON) {
        mesh_peer_fn lookup = (mesh_peer_fn)esp_mesh_quick_funcs[28 / 4];
        if (((lookup(frame + offsetof(struct net80211_frame, addr2),
                     0, rssi) - 2u) & ~2u) == 0)
            goto accepted;
    }

    if (memcmp(frame + offsetof(struct net80211_frame, addr2),
               node + offsetof(struct net80211_node, macaddr), 6) != 0) {
        if (kind == IEEE80211_FC0_TYPE_MGT &&
            subtype == IEEE80211_FC0_SUBTYPE_ACTION)
            goto accepted;
        if ((*SCAN_ADDR(ss_state) & NET80211_SCAN_SS_RUNNING) &&
            kind == IEEE80211_FC0_TYPE_MGT &&
            (subtype == IEEE80211_FC0_SUBTYPE_BEACON ||
             subtype == IEEE80211_FC0_SUBTYPE_PROBE_RESP))
            goto accepted;
        if (load32((const uint8_t *)&g_ic +
                   offsetof(struct ieee80211com, mesh_enabled)) == 0 ||
            kind != IEEE80211_FC0_TYPE_MGT ||
            subtype != IEEE80211_FC0_SUBTYPE_BEACON)
            goto recycle;
    }

accepted:
    sta[offsetof(struct net80211_vap, last_rx_channel)] = (uint8_t)channel;
    if (!(fc0 & IEEE80211_FC0_TYPE_CTL) &&
        !(frame[offsetof(struct net80211_frame, addr1)] & 1u)) {
        uint32_t tid = ieee80211_gettid(frame);
        uint16_t seq = load16(
            frame + offsetof(struct net80211_frame, seq_ctrl));
        int check_retry = 1;

        store16(buf_bytes + offsetof(struct net80211_ebuf, flags),
                (uint16_t)(seq >> 4));

        if (kind == IEEE80211_FC0_TYPE_MGT) {
            tid = IEEE80211_RX_SEQ_SIZE - 1;
            if (subtype == IEEE80211_FC0_SUBTYPE_ACTION) {
                uint32_t body_offset =
                    (frame[offsetof(struct net80211_frame, fc1)] &
                     IEEE80211_FC1_PROTECTED) ? 32u :
                                               sizeof(struct net80211_frame);
                const uint8_t *body = frame + body_offset;

                if (body[0] == 127u &&
                    memcmp(body + 1, espnow_oui, sizeof espnow_oui) == 0) {
                    if (length < body_offset + 8u)
                        goto recycle;
                    goto set_lengths;
                }
            } else if (subtype == IEEE80211_FC0_SUBTYPE_PROBE_RESP) {
                if (check_bss_queue(frame +
                                    offsetof(struct net80211_frame, addr2)) != 0) {
                    wifi_log(1, 36, 5,
                             "probe ap already in q: %02x:%02x:%02x:%02x:%02x:%02x, discard",
                             (unsigned)frame[offsetof(struct net80211_frame, addr2)],
                             (unsigned)frame[offsetof(struct net80211_frame, addr2) + 1],
                             (unsigned)frame[offsetof(struct net80211_frame, addr2) + 2],
                             (unsigned)frame[offsetof(struct net80211_frame, addr2) + 3],
                             (unsigned)frame[offsetof(struct net80211_frame, addr2) + 4],
                             (unsigned)frame[offsetof(struct net80211_frame, addr2) + 5]);
                    goto recycle;
                }
            } else if (subtype == IEEE80211_FC0_SUBTYPE_AUTH) {
                check_retry = 0;
            }
        } else if (kind == IEEE80211_FC0_TYPE_DATA &&
                   (fc0 & 0xc0u) == 0xc0u) {
            goto set_lengths;
        }

        uint8_t *seq_slot = node + offsetof(struct net80211_node, rxseqs) +
                            sizeof(uint16_t) * tid;
        uint8_t *reset_slot = node +
            offsetof(struct net80211_node, rxseq_reset) + tid;
        if (*reset_slot != 0) {
            *reset_slot = 0;
        } else if (check_retry &&
                   (frame[offsetof(struct net80211_frame, fc1)] &
                    IEEE80211_FC1_RETRY) &&
                   load16(seq_slot) == seq &&
                   loadptr(sta + offsetof(struct net80211_vap, bcast_node)) !=
                       node) {
            wifi_log(1, 36, 5, "sta recv dup seq=%d tid=%d, discard", (int)seq, (int)tid);
            goto recycle;
        }
        store16(seq_slot, seq);
    }

set_lengths:
    hlen = header_length(frame);
    store16(buf_bytes + offsetof(struct net80211_ebuf, len),
            (uint16_t)(length - 4u - hlen));
    store16(buf_bytes + offsetof(struct net80211_ebuf, hdr_len),
            (uint16_t)hlen);

    if (kind == IEEE80211_FC0_TYPE_CTL) {
        sta_recv_ctl(node, buf, subtype);
        goto recycle;
    }

    if (kind == IEEE80211_FC0_TYPE_MGT) {
        store16(g_hmac_cnt + 10, (uint16_t)(load16(g_hmac_cnt + 10) + 1u));
        if (same_address)
            goto recycle;
        if (direction != IEEE80211_FC1_DIR_NODS) {
            wifi_log(1, 36, 5, "mgmt dir=%d not NODS",
                     (unsigned)direction);
            goto recycle;
        }
        if (length <= 23u)
            goto recycle;
        if (load16((const uint8_t *)&g_ic +
                   offsetof(struct ieee80211com, sta_security) +
                   offsetof(struct net80211_sta_security, pmf_config)) != 0 &&
            (frame[offsetof(struct net80211_frame, addr1)] & 1u) &&
            sta_bip_check(buf) != 0)
            goto recycle;
        sta_recv_mgmt(sta, buf, subtype, (int32_t)rssi, channel);
        goto recycle;
    }

    if (kind != IEEE80211_FC0_TYPE_DATA)
        goto recycle;

    store32(g_hmac_cnt + 4, load32(g_hmac_cnt + 4) + 1u);
    if (loadptr(sta + offsetof(struct net80211_vap, bss)) == NULL ||
        length < hlen ||
        (direction != IEEE80211_FC1_DIR_FROMDS &&
         direction != IEEE80211_FC1_DIR_DSTODS))
        goto drop_data;
    if (ieee80211_ampdu_reorder(node, buf) != 0)
        return 8;

data_decap:
    if (direction != IEEE80211_FC1_DIR_FROMDS)
        goto drop_data;

    if (frame[offsetof(struct net80211_frame, fc1)] &
        IEEE80211_FC1_PROTECTED) {
        crypto_key = ieee80211_crypto_decap(node, buf, hlen);
        if (crypto_key == NULL)
            goto drop_data;
    } else {
        uint8_t *descriptor = loadptr(
            buf_bytes + offsetof(struct net80211_ebuf, desc));
        uint32_t payload = load32(
            descriptor + offsetof(struct net80211_lldesc, buf));
        store32(descriptor + offsetof(struct net80211_lldesc, buf),
                payload + load16(
                              buf_bytes +
                              offsetof(struct net80211_ebuf, hdr_len)));
    }

    uint8_t qos = subtype == IEEE80211_FC0_SUBTYPE_QOS_DATA
                      ? frame[sizeof(struct net80211_frame)]
                      : 0;
    buf = ieee80211_decap(buf, frame, length, hlen);
    if (buf == NULL)
        return 8;

    if (sta_rx_eapol(sta, node, buf) == 1)
        goto drop_data;
    buf_bytes = (uint8_t *)buf;
    if (crypto_key == NULL &&
        ((const uint8_t *)&g_ic)[offsetof(struct ieee80211com, sta_security) +
                                offsetof(struct net80211_sta_security,
                                         authmode)] != 1)
        goto drop_data;

    if (qos & 0x80u) {
        store16(g_hmac_cnt + 18, (uint16_t)(load16(g_hmac_cnt + 18) + 1u));
        buf = ieee80211_decap_amsdu(sta, buf);
        if (buf == NULL)
            return 8;
    }

    buf_bytes = (uint8_t *)buf;
    if (load32((const uint8_t *)&g_ic +
               offsetof(struct ieee80211com, mesh_enabled)) != 0 &&
        (load32(buf_bytes + offsetof(struct net80211_ebuf, flags)) &
         0x10000u)) {
        if (load32(sta + offsetof(struct net80211_vap, state)) ==
            NET80211_S_RUN) {
            mesh_interval_fn interval =
                (mesh_interval_fn)esp_mesh_quick_funcs[40 / 4];
            uint32_t delay = interval() * 1000u;
            timer_arm_fn arm = (timer_arm_fn)OSI_SLOT(_timer_arm);
            arm(sta + offsetof(struct net80211_vap, beacon_timer), delay, 0);
        }

        mesh_rx_fn receive = (mesh_rx_fn)mesh_rxcb;
        if (receive != NULL) {
            uint8_t *data = frame_data(buf);
            receive(0, data,
                    load16(buf_bytes + offsetof(struct net80211_ebuf, len)),
                    data + offsetof(struct net80211_ether_header, src),
                    load16(buf_bytes + offsetof(struct net80211_ebuf, flags)));
        }
        goto drop_data;
    }

    if (sta_rxcb == NULL)
        goto drop_data;
    pm_hmac_rx_data_process(
        frame_data(buf),
        load16(buf_bytes + offsetof(struct net80211_ebuf, len)));
    if (same_address)
        goto drop_data;
    ((sta_rx_fn)sta_rxcb)(
        frame_data(buf),
        load16(buf_bytes + offsetof(struct net80211_ebuf, len)), buf);
    return IEEE80211_FC0_TYPE_DATA;

drop_data:
    kind = IEEE80211_FC0_TYPE_DATA;
recycle:
    ic_ebuf_recycle_rx(buf);
    return (int)kind;
}

#undef SCAN_ADDR
#undef OSI_SLOT
