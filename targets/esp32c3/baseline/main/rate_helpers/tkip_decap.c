/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"

extern uint8_t g_ic[];
extern uint8_t ieee80211_gettid(const uint8_t *);

typedef uint32_t __attribute__((__may_alias__)) word32;
typedef uint16_t __attribute__((__may_alias__)) word16;

static inline uint32_t load32(const uint8_t *p)
{
    return *(const word32 *)p;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(word32 *)p = value;
}

int tkip_decap(uint8_t *key, uint8_t *buf, uint32_t hdrlen)
{
    uint8_t *desc = (uint8_t *)(uintptr_t)load32(
        buf + offsetof(struct net80211_ebuf, desc));
    uint8_t *frame = (uint8_t *)(uintptr_t)load32(
        desc + offsetof(struct net80211_lldesc, buf));
    const uint8_t *iv = frame + hdrlen;

    if ((iv[3] & 0x20u) == 0)
        return 0;
    if ((load32(g_ic + 28) & 0x04000000u) != 0)
        return 0;

    uint8_t tid = ieee80211_gettid(frame);
    uint32_t lo = (uint32_t)iv[2] |
                  ((uint32_t)iv[0] << 8) |
                  ((uint32_t)iv[4] << 16) |
                  ((uint32_t)iv[5] << 24);
    uint32_t hi = (uint32_t)iv[6] | ((uint32_t)iv[7] << 8);

    uint8_t *slot = key + offsetof(struct net80211_key, replay) +
                    sizeof(struct net80211_pn) * (uint32_t)tid;
    uint32_t old_lo = load32(slot);
    uint32_t old_hi = load32(slot + 4);

    if (old_lo != UINT32_MAX || old_hi != UINT32_MAX) {
        if (lo == old_lo && hi == old_hi)
            return 0;

        uint32_t delta_hi = hi - old_hi - (uint32_t)(lo < old_lo);
        if ((delta_hi & 0x8000u) != 0)
            return 0;
    }

    store32(slot, lo);
    store32(slot + 4, hi);

    const uint8_t *cipher = (const uint8_t *)(uintptr_t)load32(
        key + offsetof(struct net80211_key, cipher));
    desc = (uint8_t *)(uintptr_t)load32(
        buf + offsetof(struct net80211_ebuf, desc));
    uint32_t prefix = load32(
        cipher + offsetof(struct net80211_cipher, header_len));
    uint32_t data = load32(desc + offsetof(struct net80211_lldesc, buf));
    uint32_t suffix = load32(
        cipher + offsetof(struct net80211_cipher, trailer_len));

    store32(desc + offsetof(struct net80211_lldesc, buf),
            data + (hdrlen + prefix));

    word16 *len = (word16 *)(buf + offsetof(struct net80211_ebuf, len));
    *len = (uint16_t)((uint32_t)*len - (prefix + suffix));

    return 1;
}
