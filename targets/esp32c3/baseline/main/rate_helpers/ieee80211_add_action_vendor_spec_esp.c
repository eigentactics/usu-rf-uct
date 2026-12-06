/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t avs_tx_content;
extern uint32_t ic_get_random(void);

uint8_t *ieee80211_add_action_vendor_spec_esp(uint8_t *dst, uint8_t type)
{
    static const uint8_t oui[3] = { 0x18, 0xfe, 0x34 };
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    uint32_t random;

    dst[0] = (uint8_t)(127 - type);
    copy(dst + 1, oui, sizeof oui);

    do {
        random = ic_get_random();
    } while (random == avs_tx_content);

    avs_tx_content = random;
    copy(dst + 4, &avs_tx_content, sizeof avs_tx_content);

    return dst + 8;
}
