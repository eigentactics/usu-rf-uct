/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"

extern uint32_t roundup2(uint32_t, uint32_t);

/* net80211_ebuf.len, read and written bytewise like retail */
#define LEN offsetof(struct net80211_ebuf, len)

uint16_t ieee80211_amsdu_adjust_last_length(uint8_t *buf,
                                           uint16_t last_length,
                                           uint16_t total_length)
{
    uint8_t padding = (uint8_t)(roundup2(last_length, 4u) - last_length);
    uint16_t stored_length =
        (uint16_t)((uint16_t)buf[LEN] | ((uint16_t)buf[LEN + 1] << 8));

    stored_length = (uint16_t)(stored_length - padding);
    buf[LEN] = (uint8_t)stored_length;
    buf[LEN + 1] = (uint8_t)(stored_length >> 8);

    return (uint16_t)(total_length - padding);
}
