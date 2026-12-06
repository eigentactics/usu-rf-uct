/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *ieee80211_add_htcap_body(uint8_t *, uint8_t *);

uint8_t *ieee80211_add_htcap_vendor(uint8_t *dst, uint8_t *arg)
{
    dst[0] = 0xdd;
    dst[1] = 30;
    dst[3] = 0x90;
    dst[4] = 0x4c;
    dst[2] = 0x00;
    dst[5] = 0x33;

    return ieee80211_add_htcap_body(dst + 6, arg);
}
