/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/output.h"

extern uint32_t roundup2(uint32_t, uint32_t);

int ieee80211_amsdu_length_check(struct net80211_ebuf *buf, uint16_t len)
{
    uint32_t padded_len = roundup2((uint32_t)buf->len + NET80211_LLC_SNAP_LEN, 4u);
    uint16_t total_len = (uint16_t)(padded_len + len);

    return total_len <= NET80211_AMSDU_MAX_LEN;
}
