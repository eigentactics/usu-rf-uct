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

extern void *ap_rxcb;
extern void *mesh_rxcb;

extern void ieee80211_output(uint32_t, void *, uint32_t);
extern void ic_ebuf_recycle_rx(struct net80211_ebuf *);

typedef void (*ap_rx_fn)(void *, uint16_t, void *);
typedef void (*mesh_rx_fn)(int, uint8_t *, uint16_t, uint8_t *, uint16_t);

static inline uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load_le32(p);
}

void hostap_deliver_data(void *context, struct net80211_ebuf *ebuf)
{
    uint8_t *data;

    (void)context;

    if (ebuf == NULL)
        return;

    uint8_t *ebuf_bytes = (uint8_t *)ebuf;
    if (load_le32((const uint8_t *)&g_ic +
                  offsetof(struct ieee80211com, mesh_enabled)) != 0 &&
        (load_le32(ebuf_bytes + offsetof(struct net80211_ebuf, flags)) &
         UINT32_C(0x10000)) != 0) {
        mesh_rx_fn cb = (mesh_rx_fn)(uintptr_t)mesh_rxcb;

        if (cb != NULL) {
            data = load_ptr(load_ptr(
                ebuf_bytes + offsetof(struct net80211_ebuf, desc)) +
                offsetof(struct net80211_lldesc, buf));
            cb(1, data,
               load_le16(ebuf_bytes + offsetof(struct net80211_ebuf, len)),
               data + offsetof(struct net80211_ether_header, src),
               load_le16(ebuf_bytes + offsetof(struct net80211_ebuf, flags)));
        }

        ic_ebuf_recycle_rx(ebuf);
        return;
    }

    if (ap_rxcb == NULL) {
        ic_ebuf_recycle_rx(ebuf);
        return;
    }

    data = load_ptr(load_ptr(
        ebuf_bytes + offsetof(struct net80211_ebuf, desc)) +
        offsetof(struct net80211_lldesc, buf));
    if ((data[offsetof(struct net80211_ether_header, dst)] & 1u) != 0 ||
        memcmp(data + offsetof(struct net80211_ether_header, dst),
               (const uint8_t *)&g_ic + offsetof(struct ieee80211com, ap_mac),
               6) != 0)
        ieee80211_output(
            1, data,
            load_le16(ebuf_bytes + offsetof(struct net80211_ebuf, len)));

    data = load_ptr(load_ptr(
        ebuf_bytes + offsetof(struct net80211_ebuf, desc)) +
        offsetof(struct net80211_lldesc, buf));
    ((ap_rx_fn)(uintptr_t)ap_rxcb)(
        data, load_le16(ebuf_bytes + offsetof(struct net80211_ebuf, len)),
        ebuf);
}
