/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "pp/esf_buf.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef int (*encap_callback_t)(void *, uint8_t *, uint8_t);

static inline __attribute__((always_inline)) uint32_t load_le32(const uint8_t *p)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

void *ieee80211_crypto_encap(uint8_t *a0, uint8_t *a1)
{
    if (a0 == 0) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_crypto.c", 107);
        for (;;) {
        }
    }

    const uint8_t *flags = (const uint8_t *)(uintptr_t)
        load_le32(a1 + offsetof(struct net80211_ebuf, txdesc));
    unsigned index;
    uint8_t key_bits = 0;

    if ((load_le32(flags + offsetof(struct net80211_txdesc, flags)) & ESF_TXDESC_GROUP_ADDR) != 0) {
        index = a0[offsetof(struct net80211_node, gtk_index)];
        unsigned key_id = index > 1u ? index - 1u : index + 1u;
        key_bits = (uint8_t)((key_id << IEEE80211_KEYID_INDEX_SHIFT) & 0xc0u);
    } else {
        index = a0[offsetof(struct net80211_node, key_index)];
    }

    uint8_t *key = (uint8_t *)(uintptr_t)load_le32(
        (const uint8_t *)&g_ic + offsetof(struct ieee80211com, keys) +
        sizeof(g_ic.keys[0]) * index);
    if (key == 0)
        return 0;

    const uint8_t *cipher = (const uint8_t *)(uintptr_t)
        load_le32(key + offsetof(struct net80211_key, cipher));
    if (cipher == 0)
        return 0;

    encap_callback_t encap = (encap_callback_t)(uintptr_t)
        load_le32(cipher + offsetof(struct net80211_cipher, encap));
    return encap(key, a1, key_bits) != 0 ? key : 0;
}
