/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef int (*decap_fn)(void *, uint8_t *, int);

static uint32_t read_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static uint8_t *read_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)read_le32(p);
}

void *ieee80211_crypto_decap(uint8_t *ctx, uint8_t *buf, int hdrlen)
{
    if (ctx == 0) {
        wifi_log(1u, 0x800u, 1u, "%s %d\n", "ieee80211_crypto.c", 154);
        for (;;) {
        }
    }

    uint32_t len = read_le16(buf + offsetof(struct net80211_ebuf, hdr_len)) +
                   read_le16(buf + offsetof(struct net80211_ebuf, len));
    uint8_t mode = ctx[offsetof(struct net80211_node, authmode)];
    if (len <= 31u)
        return 0;

    uint8_t *frame = read_ptr(read_ptr(
        buf + offsetof(struct net80211_ebuf, desc)) +
        offsetof(struct net80211_lldesc, buf));
    unsigned index;

    if ((frame[offsetof(struct net80211_frame, addr1)] & 1u) == 0) {
        index = ctx[offsetof(struct net80211_node, key_index)];
    } else {
        const uint8_t *iv = frame + hdrlen;
        unsigned flags = iv[3];

        if (mode == WIFI_AUTH_WAPI_PSK) {
            index = iv[0];
        } else if ((flags & IEEE80211_KEYID_EXT_IV) == 0) {
            index = ctx[offsetof(struct net80211_node, gtk_index)];
        } else {
            index = ctx[offsetof(struct net80211_node, rx_key_index) +
                        (flags >> IEEE80211_KEYID_INDEX_SHIFT)];
            if (index == 255u)
                return 0;
        }
    }

    uint8_t *key = read_ptr((const uint8_t *)&g_ic +
                            offsetof(struct ieee80211com, keys) +
                            sizeof(g_ic.keys[0]) * index);
    if (key == 0)
        return 0;

    const uint8_t *ops = read_ptr(key + offsetof(struct net80211_key, cipher));
    decap_fn decap = (decap_fn)(uintptr_t)read_le32(
        ops + offsetof(struct net80211_cipher, decap));
    return decap(key, buf, hdrlen) != 0 ? key : 0;
}
