/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Frame buffers ("eb", the ebuf of the retail logs) as libnet80211 sees
 * them. libpp allocates and owns these buffers; only the fields that the
 * net80211 data path reads or writes are named here, and every named
 * offset is pinned by a static assertion.
 */
#ifndef NET80211_EBUF_H
#define NET80211_EBUF_H

#include <stddef.h>
#include <stdint.h>

/* Receive metadata published through an ebuf's data and ctrl pointers. */
struct net80211_rx_control {
    int8_t rssi;                     /* +0x00 */
    uint8_t reserved_01[0x1c - 0x01];
    uint32_t flags;                  /* +0x1c: scan_parse_beacon uses bit 31 */
};

struct net80211_rx_metadata {
    uint32_t reserved_00;
    uint32_t timestamp;              /* +0x04: copied into node RX timestamps */
    uint8_t channel;                 /* +0x08 */
};

/*
 * DMA link descriptor. Same layout as ESP-IDF lldesc_t
 * (components/esp_rom/include/esp_rom_lldesc.h); the control word is kept
 * as a plain word so the masks below compile to the retail accesses.
 */
struct net80211_lldesc {
    uint32_t ctrl;            /* +0x0: LLDESC_* fields */
    uint8_t *buf;             /* +0x4: frame data, starting at the 802.11 header */
    void *next;               /* +0x8 */
};

#define LLDESC_SIZE_M     0x00000fffu
#define LLDESC_LENGTH_S   12
#define LLDESC_LENGTH_M   0x00fff000u
#define LLDESC_OFFSET_M   0x1f000000u
#define LLDESC_SOSF       0x20000000u /* start of sub-frame */
#define LLDESC_EOF        0x40000000u /* end of frame */
#define LLDESC_OWNER      0x80000000u /* owned by hardware */

/*
 * The 36-byte transmit descriptor attached to an ebuf at +0x2c.  Keep the
 * incompletely understood words generic; the named fields are backed by
 * single-purpose writers in ieee80211_set_tx_{desc,pti}().
 */
struct net80211_txdesc {
    uint32_t flags;             /* +0x00: raw-frame, queue and encryption flags */
    uint32_t classification;    /* +0x04: low nibble TID, next nibble access category */
    uint8_t reserved_08[0x0c - 0x08];
    uint8_t rate;               /* +0x0c: PHY rate code; esp_wifi_80211_tx() stores ic_get_80211_tx_rate(), the ESP-NOW builder ic_get_espnow_rate(); ieee80211_get_tx_info_from_eb() reports it as wifi_tx_info_t.rate */
    uint8_t reserved_0d[0x10 - 0x0d];
    uint32_t control;           /* +0x10: interface/rate-control fields */
    union {
        uint32_t duration;      /* +0x14: EAPOL/WAPI duration override */
        uint32_t cb_mask;       /* +0x14: tx_cb[] slots to call on completion, one bit each (pp/esf_buf.h esf_txdesc.cb_mask; net80211/output.h NET80211_TX_CB_*): ieee80211_output_process() sets slot 3 (EAPOL) or 16 (WAPI), ieee80211_encap_esfbuf() slots 10-12 */
    };
    uint32_t timestamp;         /* +0x18: WIFI_MAC_CLOCK_REG at enqueue */
    uint32_t sched;             /* +0x1c: ic_get_default_sched(), stored by esp_wifi_80211_tx() and the action-frame builders */
    uint8_t pti;                /* +0x20: coexistence PTI from OS adapter get_pti */
    uint8_t reserved_21;
    uint16_t pti_valid;         /* +0x22: ieee80211_set_tx_pti() stores 1 */
};

/* Bits of net80211_txdesc.flags. */
#define NET80211_TXDESC_PREFIXED 0x00040000u /* PP_TXDESC_PREFIXED (pp/pp.h): the 802.11 header follows an 8-byte prefix */
#define NET80211_TXDESC_NO_RETRY 0x10000000u /* lmacProcessShortRetryFail() fails the frame instead of retrying it */

struct net80211_ebuf {
    void *netstack_buf;              /* +0x00: retained network-stack buffer for cached TX */
    struct net80211_lldesc *desc; /* +0x04 */
    struct net80211_lldesc *desc_last; /* +0x08: final descriptor in the data chain */
    uint8_t reserved_0c[0x10 - 0x0c];
    union {
        uint8_t *data;               /* +0x10: allocation base before descriptor headroom */
        struct net80211_rx_control *rx_control;
    };
    union {
        uint32_t lens;            /* +0x14: hdr_len and len, stored together by the frame builders */
        struct {
            uint16_t hdr_len;     /* +0x14: 802.11 header length (24 for a null data frame) */
            uint16_t len;         /* +0x16: frame length, summed into the A-MPDU reorder byte count */
        };
    };
    union {
        uint8_t reserved_18[0x1c - 0x18];
        struct {
            uint16_t rx_info;        /* +0x18: copied into scan-result records */
            uint16_t reserved_1a;
        };
    };
    uint32_t flags;                  /* +0x1c: cached/raw TX metadata */
    void *reserved_20;
    void *trc;                       /* +0x24: rate-control record */
    struct net80211_ebuf *next;      /* +0x28: TX queue link */
    union {
        uint32_t *ctrl;              /* +0x2c: RX metadata; word 1 is the receive timestamp */
        struct net80211_rx_metadata *rx_metadata;
        struct net80211_txdesc *txdesc; /* +0x2c: TX descriptor */
    };
};

_Static_assert(sizeof(struct net80211_lldesc) == 12, "lldesc_t size");
_Static_assert(offsetof(struct net80211_rx_control, flags) == 0x1c,
               "RX control flags");
_Static_assert(offsetof(struct net80211_rx_metadata, timestamp) == 0x04,
               "RX metadata timestamp");
_Static_assert(offsetof(struct net80211_rx_metadata, channel) == 0x08,
               "RX metadata channel");
_Static_assert(offsetof(struct net80211_lldesc, buf) == 0x4, "lldesc_t buf");
_Static_assert(offsetof(struct net80211_txdesc, classification) == 0x04, "txdesc classification");
_Static_assert(offsetof(struct net80211_txdesc, rate) == 0x0c, "txdesc rate");
_Static_assert(offsetof(struct net80211_txdesc, control) == 0x10, "txdesc control");
_Static_assert(offsetof(struct net80211_txdesc, duration) == 0x14, "txdesc duration");
_Static_assert(offsetof(struct net80211_txdesc, cb_mask) == 0x14, "txdesc cb_mask");
_Static_assert(offsetof(struct net80211_txdesc, timestamp) == 0x18, "txdesc timestamp");
_Static_assert(offsetof(struct net80211_txdesc, sched) == 0x1c, "txdesc sched");
_Static_assert(offsetof(struct net80211_txdesc, pti) == 0x20, "txdesc pti");
_Static_assert(offsetof(struct net80211_txdesc, pti_valid) == 0x22, "txdesc pti_valid");
_Static_assert(sizeof(struct net80211_txdesc) == 36, "txdesc size");
_Static_assert(offsetof(struct net80211_ebuf, netstack_buf) == 0x00, "ebuf netstack_buf");
_Static_assert(offsetof(struct net80211_ebuf, desc) == 0x04, "ebuf desc");
_Static_assert(offsetof(struct net80211_ebuf, desc_last) == 0x08, "ebuf desc_last");
_Static_assert(offsetof(struct net80211_ebuf, data) == 0x10, "ebuf data");
_Static_assert(offsetof(struct net80211_ebuf, hdr_len) == 0x14, "ebuf hdr_len");
_Static_assert(offsetof(struct net80211_ebuf, len) == 0x16, "ebuf len");
_Static_assert(offsetof(struct net80211_ebuf, rx_info) == 0x18,
               "ebuf RX info");
_Static_assert(offsetof(struct net80211_ebuf, flags) == 0x1c, "ebuf flags");
_Static_assert(offsetof(struct net80211_ebuf, trc) == 0x24, "ebuf trc");
_Static_assert(offsetof(struct net80211_ebuf, next) == 0x28, "ebuf next");
_Static_assert(offsetof(struct net80211_ebuf, ctrl) == 0x2c, "ebuf ctrl");
_Static_assert(offsetof(struct net80211_ebuf, rx_metadata) == 0x2c,
               "ebuf RX metadata");
_Static_assert(offsetof(struct net80211_ebuf, txdesc) == 0x2c, "ebuf txdesc");
_Static_assert(sizeof(struct net80211_ebuf) == 48, "ebuf size");

#endif
