/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *get_iav_key(const uint8_t *);

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static inline void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

int ieee80211_decrypt_espnow_pkt(uint8_t *pkt)
{
    const uint8_t *initial_desc =
        (const uint8_t *)(uintptr_t)load_le32(pkt + 4);
    uint32_t frame_addr = load_le32(initial_desc + 4);
    const uint8_t *key =
        get_iav_key((const uint8_t *)(uintptr_t)(frame_addr + 10u));

    if (key == 0)
        return -1;

    const uint8_t *cipher =
        (const uint8_t *)(uintptr_t)load_le32(key + 160);
    uint8_t *desc = (uint8_t *)(uintptr_t)load_le32(pkt + 4);
    uint32_t header_len = load_le32(cipher + 4);
    uint32_t trailer_len = load_le32(cipher + 8);
    uint32_t old_len = (uint32_t)pkt[22] | ((uint32_t)pkt[23] << 8);

    store_le32(desc + 4, frame_addr + (header_len + 24u));

    uint16_t new_len = (uint16_t)(old_len - (header_len + trailer_len));
    pkt[22] = (uint8_t)new_len;
    pkt[23] = (uint8_t)(new_len >> 8);

    return 0;
}
