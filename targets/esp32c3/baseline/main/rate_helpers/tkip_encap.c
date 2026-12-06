/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/ic.h"

extern uint8_t tkip_ic[] __asm__("g_ic");
extern uint32_t tkip[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(p, n)  (*(volatile uint8_t *)((p) + (n)))
#define U16(p, n) (*(volatile alias_u16 *)((p) + (n)))
#define U32(p, n) (*(volatile alias_u32 *)((p) + (n)))

int tkip_encap(uint8_t *key, uint8_t *buf, uint8_t keyid)
{
    /* g_ic.flags bit 26 (not otherwise identified) refuses TKIP encryption. */
    if (U32(tkip_ic, offsetof(struct ieee80211com, flags)) & UINT32_C(0x04000000))
        return 0;

    uint8_t *desc = (uint8_t *)(uintptr_t)U32(
        buf, offsetof(struct net80211_ebuf, desc));
    uint32_t header_len = U32(
        (uint8_t *)tkip, offsetof(struct net80211_cipher, header_len));
    uint32_t data_addr = U32(
        desc, offsetof(struct net80211_lldesc, buf)) - header_len;
    U32(desc, offsetof(struct net80211_lldesc, buf)) = data_addr;
    uint8_t *iv = (uint8_t *)(uintptr_t)data_addr;

    uint32_t len = U16(buf, offsetof(struct net80211_ebuf, len)) + header_len;
    uint8_t tsc1 = U8(key, offsetof(struct net80211_key, tx_pn.lo) + 1);
    U16(buf, offsetof(struct net80211_ebuf, len)) = (uint16_t)len;

    U8(iv, 0) = tsc1;
    U8(iv, 1) = (uint8_t)((tsc1 & 0x7f) | 0x20);  /* WEPSeed[1] = (TSC1 | 0x20) & 0x7f */
    uint32_t low = U32(key, offsetof(struct net80211_key, tx_pn.lo));
    U8(iv, 3) = (uint8_t)(keyid | IEEE80211_KEYID_EXT_IV);
    U8(iv, 2) = (uint8_t)low;
    U8(iv, 4) = (uint8_t)U16(
        key, offsetof(struct net80211_key, tx_pn.lo) + 2);
    U8(iv, 5) = U8(key, offsetof(struct net80211_key, tx_pn.lo) + 3);
    U8(iv, 6) = (uint8_t)U32(
        key, offsetof(struct net80211_key, tx_pn.hi));
    U8(iv, 7) = (uint8_t)(U32(
        key, offsetof(struct net80211_key, tx_pn.hi)) >> 8);

    low = U32(key, offsetof(struct net80211_key, tx_pn.lo));
    uint32_t high = U32(key, offsetof(struct net80211_key, tx_pn.hi));
    uint32_t next_low = low + UINT32_C(3);
    U32(key, offsetof(struct net80211_key, tx_pn.lo)) = next_low;
    U32(key, offsetof(struct net80211_key, tx_pn.hi)) =
        high + (uint32_t)(next_low < low);

    return 1;
}
