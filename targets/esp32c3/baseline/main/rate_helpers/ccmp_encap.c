/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"

extern uint32_t ccmp[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load16(const volatile void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t load32(const volatile void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void store16(volatile void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static inline void store32(volatile void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

int ccmp_encap(uint8_t *key, uint8_t *packet, uint8_t keyid)
{
    volatile uint8_t *buffer =
        (volatile uint8_t *)(uintptr_t)load32(
            packet + offsetof(struct net80211_ebuf, desc));
    uint32_t header_size = load32((const uint8_t *)ccmp +
                                  offsetof(struct net80211_cipher, header_len));
    uint32_t header_addr = load32(
        buffer + offsetof(struct net80211_lldesc, buf)) - header_size;
    store32(buffer + offsetof(struct net80211_lldesc, buf), header_addr);
    store16(packet + offsetof(struct net80211_ebuf, len),
            (uint16_t)(load16(packet + offsetof(struct net80211_ebuf, len)) +
                       header_size));

    uint32_t old_lo = load32(key + offsetof(struct net80211_key, tx_pn.lo));
    uint32_t old_hi = load32(key + offsetof(struct net80211_key, tx_pn.hi));
    uint32_t lo = old_lo + 3u;
    uint32_t hi = old_hi + (uint32_t)(lo < old_lo);
    store32(key + offsetof(struct net80211_key, tx_pn.lo), lo);
    store32(key + offsetof(struct net80211_key, tx_pn.hi), hi);

    volatile uint8_t *header = (volatile uint8_t *)(uintptr_t)header_addr;
    const volatile uint8_t *key_bytes = key;

#define CCMP(f) offsetof(struct net80211_ccmp_header, f)
    header[CCMP(pn0)] = (uint8_t)lo;
    uint32_t reloaded_lo = load32(key + offsetof(struct net80211_key, tx_pn.lo));
    header[CCMP(reserved)] = 0;
    header[CCMP(key_id)] = (uint8_t)(keyid | IEEE80211_KEYID_EXT_IV);
    header[CCMP(pn1)] = (uint8_t)(reloaded_lo >> 8);
    header[CCMP(pn2)] = (uint8_t)load16(
        key + offsetof(struct net80211_key, tx_pn.lo) + 2);
    header[CCMP(pn3)] = key_bytes[offsetof(struct net80211_key, tx_pn.lo) + 3];
    header[CCMP(pn4)] = (uint8_t)load32(key + offsetof(struct net80211_key, tx_pn.hi));
    header[CCMP(pn5)] = (uint8_t)(load32(
        key + offsetof(struct net80211_key, tx_pn.hi)) >> 8);

    return 1;
}
