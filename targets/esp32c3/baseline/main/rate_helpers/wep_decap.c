/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

int wep_decap(uint8_t *key, uint8_t *frame, uint32_t offset)
{
    const uint8_t *cipher = (const uint8_t *)(uintptr_t)load_le32(
        key + offsetof(struct net80211_key, cipher));
    uint8_t *buffer = (uint8_t *)(uintptr_t)load_le32(
        frame + offsetof(struct net80211_ebuf, desc));
    uint32_t header_len = load_le32(
        cipher + offsetof(struct net80211_cipher, header_len));
    uint32_t data = load_le32(
        buffer + offsetof(struct net80211_lldesc, buf));
    uint32_t trailer_len = load_le32(
        cipher + offsetof(struct net80211_cipher, trailer_len));

    store_le32(buffer + offsetof(struct net80211_lldesc, buf),
               data + offset + header_len);

    uint32_t len = (uint32_t)frame[offsetof(struct net80211_ebuf, len)] |
                   ((uint32_t)frame[offsetof(struct net80211_ebuf, len) + 1] << 8);
    uint16_t new_len = (uint16_t)(len - (header_len + trailer_len));
    frame[offsetof(struct net80211_ebuf, len)] = (uint8_t)new_len;
    frame[offsetof(struct net80211_ebuf, len) + 1] = (uint8_t)(new_len >> 8);

    return 1;
}
