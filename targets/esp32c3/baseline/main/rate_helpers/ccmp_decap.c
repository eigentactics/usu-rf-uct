/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"

extern uint8_t ieee80211_gettid(const uint8_t *);

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static inline void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

int ccmp_decap(uint8_t *key, uint8_t *buf, uint32_t hdrlen)
{
    uint8_t *desc = (uint8_t *)(uintptr_t)load_le32(
        buf + offsetof(struct net80211_ebuf, desc));
    const uint8_t *frame = (const uint8_t *)(uintptr_t)load_le32(
        desc + offsetof(struct net80211_lldesc, buf));
    const uint8_t *iv = frame + hdrlen;

    if ((iv[3] & 0x20u) == 0)
        return 0;

    uint8_t tid = ieee80211_gettid(frame);
    uint32_t pn_lo = (uint32_t)iv[0] |
                     ((uint32_t)iv[1] << 8) |
                     ((uint32_t)iv[4] << 16) |
                     ((uint32_t)iv[5] << 24);
    uint32_t pn_hi = (uint32_t)iv[6] | ((uint32_t)iv[7] << 8);
    uint8_t *replay = key + offsetof(struct net80211_key, replay) +
                      sizeof(struct net80211_pn) * tid;
    uint32_t old_lo = load_le32(replay);
    uint32_t old_hi = load_le32(replay + 4);

    if (old_lo != UINT32_MAX || old_hi != UINT32_MAX) {
        if (old_lo == pn_lo && old_hi == pn_hi)
            return 0;

        uint32_t delta_hi = pn_hi - old_hi - (uint32_t)(pn_lo < old_lo);
        if ((delta_hi & 0x8000u) != 0)
            return 0;
    }

    store_le32(replay, pn_lo);
    store_le32(replay + 4, pn_hi);

    const uint8_t *cipher =
        (const uint8_t *)(uintptr_t)load_le32(
            key + offsetof(struct net80211_key, cipher));
    desc = (uint8_t *)(uintptr_t)load_le32(
        buf + offsetof(struct net80211_ebuf, desc));
    uint32_t cipher_hdrlen = load_le32(
        cipher + offsetof(struct net80211_cipher, header_len));
    uint32_t data_addr = load_le32(
        desc + offsetof(struct net80211_lldesc, buf));
    uint32_t cipher_trailerlen = load_le32(
        cipher + offsetof(struct net80211_cipher, trailer_len));

    store_le32(desc + offsetof(struct net80211_lldesc, buf),
               data_addr + (hdrlen + cipher_hdrlen));

    uint32_t len = (uint32_t)buf[offsetof(struct net80211_ebuf, len)] |
                   ((uint32_t)buf[offsetof(struct net80211_ebuf, len) + 1] << 8);
    len -= cipher_hdrlen + cipher_trailerlen;
    buf[offsetof(struct net80211_ebuf, len)] = (uint8_t)len;
    buf[offsetof(struct net80211_ebuf, len) + 1] = (uint8_t)(len >> 8);

    return 1;
}
