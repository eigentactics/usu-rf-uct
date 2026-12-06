/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];
extern int ieee80211_is_action_category_robust(int);
extern uint16_t ieee80211w_get_active_igtk_key_id(uint32_t);
extern int ieee80211_crypto_bip_encrypt(uint32_t, void *, uint32_t);

static const uint8_t *load_ptr_le32(const uint8_t *p)
{
    uint32_t addr = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);

    return (const uint8_t *)(uintptr_t)addr;
}

int add_mic_ie_bip(uint8_t *buf)
{
    const uint8_t *desc = load_ptr_le32(buf + 4);
    const uint8_t *frame = load_ptr_le32(desc + 4);

    switch (frame[0] & 0xf0u) {
    case 0xa0:
    case 0xc0:
        break;
    case 0xd0:
        if (!ieee80211_is_action_category_robust(frame[24]))
            return 0;
        break;
    default:
        return 0;
    }

    if (ieee80211w_get_active_igtk_key_id(1) == UINT16_MAX)
        return 0;

    uint32_t key = (uint32_t)g_ic[0x29c]
                 | ((uint32_t)g_ic[0x29d] << 8);

    return ieee80211_crypto_bip_encrypt(1, buf, key);
}
