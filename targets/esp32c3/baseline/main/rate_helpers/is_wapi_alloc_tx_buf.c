/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/crypto.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "pp/pp.h"

/* g_ic as an unsized byte view (the declaration this body was built with). */
extern uint8_t wapi_ic[] __asm__("g_ic");

static uint32_t load_u32(const void *src)
{
    uint32_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

int is_wapi_alloc_tx_buf(uint8_t *buf)
{
    if ((load_u32(buf + offsetof(struct net80211_node, flags)) & NET80211_NODE_F_CONNECTED) == 0)
        return 0;

    /* g_ic.keys[node->key_index] */
    uint32_t entry = load_u32(wapi_ic + sizeof(void *) *
                              (offsetof(struct ieee80211com, keys) / sizeof(void *) +
                               buf[offsetof(struct net80211_node, key_index)]));
    if (entry == 0)
        return 0;

    uint32_t state = load_u32((const uint8_t *)(uintptr_t)entry +
                              offsetof(struct net80211_key, cipher));
    return load_u32((const uint8_t *)(uintptr_t)state +
                    offsetof(struct net80211_cipher, id)) == PP_CIPHER_SMS4;
}
