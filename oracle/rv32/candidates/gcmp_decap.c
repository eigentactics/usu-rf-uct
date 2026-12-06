/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ieee80211_gettid(const uint8_t *);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

int gcmp_decap(uint8_t *ctx, uint8_t *packet, uint32_t hdrlen)
{
    uint8_t *buf = (uint8_t *)(uintptr_t)load_le32(packet + 4);
    const uint8_t *frame = (const uint8_t *)(uintptr_t)load_le32(buf + 4);
    const uint8_t *iv = frame + hdrlen;

    if ((iv[3] & 0x20u) == 0)
        return 0;

    uint8_t tid = ieee80211_gettid(frame);
    uint32_t pn_lo = (uint32_t)iv[0] |
                     ((uint32_t)iv[1] << 8) |
                     ((uint32_t)iv[4] << 16) |
                     ((uint32_t)iv[5] << 24);
    uint32_t pn_hi = (uint32_t)iv[6] | ((uint32_t)iv[7] << 8);

    uint8_t *replay = ctx + 8u + 8u * (uint32_t)tid;
    uint32_t old_lo = load_le32(replay);
    uint32_t old_hi = load_le32(replay + 4);

    if (old_lo != UINT32_MAX || old_hi != UINT32_MAX) {
        if (pn_lo == old_lo && pn_hi == old_hi)
            return 0;

        uint32_t delta_lo = pn_lo - old_lo;
        uint32_t delta_hi = pn_hi - old_hi - (uint32_t)(pn_lo < delta_lo);
        if ((delta_hi & UINT32_C(0x8000)) != 0)
            return 0;
    }

    store_le32(replay, pn_lo);
    store_le32(replay + 4, pn_hi);

    const uint8_t *params =
        (const uint8_t *)(uintptr_t)load_le32(ctx + 160);
    buf = (uint8_t *)(uintptr_t)load_le32(packet + 4);
    uint32_t prefix = load_le32(params + 4);
    uint32_t data = load_le32(buf + 4);
    uint32_t suffix = load_le32(params + 8);
    store_le32(buf + 4, data + (hdrlen + prefix));

    uint32_t len = (uint32_t)packet[22] | ((uint32_t)packet[23] << 8);
    uint16_t new_len = (uint16_t)(len - (prefix + suffix));
    packet[22] = (uint8_t)new_len;
    packet[23] = (uint8_t)(new_len >> 8);
    return 1;
}
