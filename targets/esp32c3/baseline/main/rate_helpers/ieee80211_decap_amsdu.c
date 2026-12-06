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

extern struct net80211_ebuf *ieee80211_decap1(
    struct net80211_ebuf *, uint32_t *);
extern struct net80211_ebuf *ic_ebuf_alloc(unsigned, unsigned, uint32_t);
extern void ic_ebuf_recycle_rx(struct net80211_ebuf *);
extern int ieee80211_output(unsigned, void *, uint16_t);

typedef int (*rx_callback)(void *, uint16_t, void *);
extern rx_callback sta_rxcb;
extern rx_callback ap_rxcb;

/* Aligned fields in the pinned RV32 firmware's buffer layout. */
typedef uint8_t *alias_ptr __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t *load_ptr(const uint8_t *base, size_t offset)
{
    return *(const alias_ptr *)(base + offset);
}

static inline uint8_t *advance_ptr(uint8_t *ptr, uint32_t bytes)
{
    return (uint8_t *)((uintptr_t)ptr + bytes);
}

int ieee80211_decap_amsdu(uint8_t *iface, struct net80211_ebuf *rx)
{
    uint8_t *rx_bytes = (uint8_t *)rx;
    uint8_t *desc = load_ptr(rx_bytes, offsetof(struct net80211_ebuf, desc));
    volatile alias_u16 *rx_len = (volatile alias_u16 *)(
        rx_bytes + offsetof(struct net80211_ebuf, len));
    uint16_t remaining = (uint16_t)(
        *rx_len - sizeof(struct net80211_ether_header));

    *(volatile alias_ptr *)(desc + offsetof(struct net80211_lldesc, buf)) =
        advance_ptr(load_ptr(desc, offsetof(struct net80211_lldesc, buf)),
                    sizeof(struct net80211_ether_header));

    for (;;) {
        uint32_t frame_len;

        *rx_len = remaining;
        if (ieee80211_decap1(rx, &frame_len) == NULL)
            break;

        struct net80211_ebuf *out = ic_ebuf_alloc(0, 7, frame_len);
        if (out == NULL)
            break;

        uint8_t *out_bytes = (uint8_t *)out;
        alias_u32 *flags = (alias_u32 *)load_ptr(
            out_bytes, offsetof(struct net80211_ebuf, ctrl));
        *flags |= UINT32_C(0x80);

        uint16_t deliver_len = (uint16_t)frame_len;
        memcpy(load_ptr(load_ptr(out_bytes,
                                 offsetof(struct net80211_ebuf, desc)),
                        offsetof(struct net80211_lldesc, buf)),
               load_ptr(load_ptr(rx_bytes,
                                 offsetof(struct net80211_ebuf, desc)),
                        offsetof(struct net80211_lldesc, buf)), frame_len);

        if (load_ptr((const uint8_t *)&g_ic,
                     offsetof(struct ieee80211com, sta_vif)) == iface) {
            rx_callback cb = sta_rxcb;
            if (cb != NULL)
                cb(load_ptr(load_ptr(out_bytes,
                                     offsetof(struct net80211_ebuf, desc)),
                            offsetof(struct net80211_lldesc, buf)),
                   deliver_len, out);
        } else if (ap_rxcb != NULL) {
            uint8_t *data = load_ptr(load_ptr(
                out_bytes, offsetof(struct net80211_ebuf, desc)),
                offsetof(struct net80211_lldesc, buf));
            if ((data[offsetof(struct net80211_ether_header, dst)] & 1u) != 0 ||
                memcmp(data + offsetof(struct net80211_ether_header, dst),
                       (const uint8_t *)&g_ic +
                           offsetof(struct ieee80211com, ap_mac), 6) != 0)
                ieee80211_output(1, data, deliver_len);

            /* Forwarding can change the callback or the output data pointer. */
            uint8_t *out_desc = load_ptr(
                out_bytes, offsetof(struct net80211_ebuf, desc));
            rx_callback cb = ap_rxcb;
            cb(load_ptr(out_desc, offsetof(struct net80211_lldesc, buf)),
               deliver_len, out);
        }

        desc = load_ptr(rx_bytes, offsetof(struct net80211_ebuf, desc));
        uint16_t old_len = *rx_len;
        uint8_t *next = advance_ptr(
            load_ptr(desc, offsetof(struct net80211_lldesc, buf)), frame_len);
        volatile alias_ptr *data_slot = (volatile alias_ptr *)(
            desc + offsetof(struct net80211_lldesc, buf));

        *data_slot = next;
        remaining = (uint16_t)(old_len - deliver_len);
        *rx_len = remaining;
        if (remaining <= 21u)
            break;

        uint32_t rounded_frame = (frame_len + 3u) & ~UINT32_C(3);
        uint32_t rounded_delivery = ((uint32_t)deliver_len + 3u) & ~UINT32_C(3);
        *data_slot = advance_ptr(next, rounded_frame - frame_len);
        remaining = (uint16_t)(old_len - rounded_delivery);
    }

    ic_ebuf_recycle_rx(rx);
    return 0;
}
