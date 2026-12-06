/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"

extern void ic_ebuf_recycle_rx(struct net80211_ebuf *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Use the external memcpy symbol even for the fixed-size address copies. */
extern void *decap_memcpy(void *, const void *, size_t) __asm__("memcpy");

/*
 * The disassembly gives the relocation to .LANCHOR0, but not the string
 * bytes. Define this macro to the recovered literal for exact log output.
 */
#ifndef DECAP_LANCHOR0_TEXT
#define DECAP_LANCHOR0_TEXT "invalid LLC/SNAP header, drop pkt!"
#endif

typedef uint16_t decap_u16 __attribute__((__may_alias__));
typedef uint32_t decap_u32 __attribute__((__may_alias__));

static inline uint16_t decap_load16(const void *p)
{
    return *(const decap_u16 *)p;
}

static inline uint32_t decap_load32(const void *p)
{
    return *(const decap_u32 *)p;
}

static inline void decap_store16(void *p, uint16_t value)
{
    *(decap_u16 *)p = value;
}

static inline void decap_store32(void *p, uint32_t value)
{
    *(decap_u32 *)p = value;
}

struct net80211_ebuf *ieee80211_decap(struct net80211_ebuf *ebuf,
                                     const uint8_t *header,
                                     uint32_t frame_len, uint32_t header_len)
{
    uint8_t saved_header[36];
    uint8_t qos = 0;
    uint8_t *desc;
    uint8_t *payload;
    uint8_t *eth;
    uint16_t type = 0;
    int strip_snap = 0;

    if ((header[offsetof(struct net80211_frame, fc0)] &
         IEEE80211_FC0_SUBTYPE_MASK) == 0x80u)
        qos = header[(header[offsetof(struct net80211_frame, fc1)] &
                      IEEE80211_FC1_DIR_MASK) == IEEE80211_FC1_DIR_DSTODS
                         ? 30 : sizeof(struct net80211_frame)];

    if (frame_len < (uint32_t)(header_len +
                               sizeof(struct net80211_ether_header))) {
        ic_ebuf_recycle_rx(ebuf);
        return NULL;
    }

    decap_memcpy(saved_header, header, header_len);

    uint8_t *ebuf_bytes = (uint8_t *)ebuf;
    uint32_t flags = decap_load32(
        ebuf_bytes + offsetof(struct net80211_ebuf, flags));
    desc = (uint8_t *)(uintptr_t)decap_load32(
        ebuf_bytes + offsetof(struct net80211_ebuf, desc));
    decap_store32(ebuf_bytes + offsetof(struct net80211_ebuf, flags),
                  flags & UINT32_C(0xfffeffff));
    payload = (uint8_t *)(uintptr_t)decap_load32(
        desc + offsetof(struct net80211_lldesc, buf));

    if (payload[0] == 0xaa && payload[1] == 0xaa && payload[2] == 3 &&
        payload[3] == 0 && payload[4] == 0 && payload[5] == 0) {
        type = (uint16_t)((uint16_t)payload[7] << 8 | payload[6]);
        strip_snap = type != 0xf380u && type != 0x3781u;
    }

    if (strip_snap) {
        if (qos & 0x80u) {
            wifi_log(1, 32, 2, DECAP_LANCHOR0_TEXT);
            ic_ebuf_recycle_rx(ebuf);
            return NULL;
        }

        uint16_t len = decap_load16(
            ebuf_bytes + offsetof(struct net80211_ebuf, len));
        eth = payload - 6;
        decap_store32(desc + offsetof(struct net80211_lldesc, buf),
                      (uint32_t)(uintptr_t)eth);
        decap_store16(ebuf_bytes + offsetof(struct net80211_ebuf, len),
                      (uint16_t)(len + 6u));
        payload[6] = (uint8_t)type;
        payload[7] = (uint8_t)(type >> 8);
    } else {
        uint32_t vendor_enabled = decap_load32(
            (const uint8_t *)&g_ic + offsetof(struct ieee80211com, mesh_enabled));
        uint16_t len = decap_load16(
            ebuf_bytes + offsetof(struct net80211_ebuf, len));

        if (vendor_enabled && payload[3] == 0x18 &&
            payload[4] == 0xfe && payload[5] == 0x34 &&
            ((uint16_t)payload[7] << 8 | payload[6]) == 0xeeee) {
            eth = payload - 6;
            decap_store32(desc + offsetof(struct net80211_lldesc, buf),
                          (uint32_t)(uintptr_t)eth);
            decap_store16(ebuf_bytes + offsetof(struct net80211_ebuf, len),
                          (uint16_t)(len + 6u));
            payload[6] = 0xee;
            payload[7] = 0xee;
            decap_store32(ebuf_bytes + offsetof(struct net80211_ebuf, flags),
                          decap_load32(ebuf_bytes +
                                       offsetof(struct net80211_ebuf, flags)) |
                              UINT32_C(0x00010000));
        } else {
            eth = payload - sizeof(struct net80211_ether_header);
            decap_store32(desc + offsetof(struct net80211_lldesc, buf),
                          (uint32_t)(uintptr_t)eth);
            decap_store16(ebuf_bytes + offsetof(struct net80211_ebuf, len),
                          (uint16_t)(len +
                                     sizeof(struct net80211_ether_header)));
        }
    }

    switch (saved_header[offsetof(struct net80211_frame, fc1)] &
            IEEE80211_FC1_DIR_MASK) {
    case IEEE80211_FC1_DIR_NODS:
        eth = decap_memcpy(eth, saved_header +
                          offsetof(struct net80211_frame, addr1), 6);
        decap_memcpy(eth + offsetof(struct net80211_ether_header, src),
                     saved_header + offsetof(struct net80211_frame, addr2), 6);
        break;
    case IEEE80211_FC1_DIR_TODS:
        eth = decap_memcpy(eth, saved_header +
                          offsetof(struct net80211_frame, addr3), 6);
        decap_memcpy(eth + offsetof(struct net80211_ether_header, src),
                     saved_header + offsetof(struct net80211_frame, addr2), 6);
        break;
    case IEEE80211_FC1_DIR_FROMDS:
        eth = decap_memcpy(eth, saved_header +
                          offsetof(struct net80211_frame, addr1), 6);
        decap_memcpy(eth + offsetof(struct net80211_ether_header, src),
                     saved_header + offsetof(struct net80211_frame, addr3), 6);
        break;
    }

    return ebuf;
}
