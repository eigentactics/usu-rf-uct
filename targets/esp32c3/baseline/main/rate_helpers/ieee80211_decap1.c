/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint8_t *load_ptr32(const uint8_t *p)
{
    uint32_t bits = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);
    return (uint8_t *)(uintptr_t)bits;
}

static void store_ptr32(uint8_t *p, uint8_t *value)
{
    uint32_t bits = (uint32_t)(uintptr_t)value;
    p[0] = (uint8_t)bits;
    p[1] = (uint8_t)(bits >> 8);
    p[2] = (uint8_t)(bits >> 16);
    p[3] = (uint8_t)(bits >> 24);
}

struct net80211_ebuf *ieee80211_decap1(struct net80211_ebuf *buf,
                                       uint32_t *length)
{
    uint8_t *buf_bytes = (uint8_t *)buf;
    if (load_le16(buf_bytes + offsetof(struct net80211_ebuf, hdr_len)) +
        load_le16(buf_bytes + offsetof(struct net80211_ebuf, len)) < 22u)
        return NULL;

    uint8_t *desc = load_ptr32(
        buf_bytes + offsetof(struct net80211_ebuf, desc));
    uint8_t *frame = load_ptr32(
        desc + offsetof(struct net80211_lldesc, buf));

    *length = (((uint32_t)frame[offsetof(struct net80211_ether_header, type)]
                << 8) |
               (uint32_t)frame[offsetof(struct net80211_ether_header, type) + 1]) +
              6u;
    frame[12] = frame[20];
    frame[13] = frame[21];
    memmove(frame + 8, frame, sizeof(struct net80211_ether_header));

    desc = load_ptr32(buf_bytes + offsetof(struct net80211_ebuf, desc));
    frame = load_ptr32(desc + offsetof(struct net80211_lldesc, buf));
    store_ptr32(desc + offsetof(struct net80211_lldesc, buf), frame + 8);

    uint16_t remaining = (uint16_t)(load_le16(
        buf_bytes + offsetof(struct net80211_ebuf, len)) - 8u);
    buf_bytes[offsetof(struct net80211_ebuf, len)] = (uint8_t)remaining;
    buf_bytes[offsetof(struct net80211_ebuf, len) + 1] =
        (uint8_t)(remaining >> 8);
    return buf;
}
