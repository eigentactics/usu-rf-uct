/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"

extern int sta_input(uint8_t *, struct net80211_ebuf *, uint32_t, uint32_t);

void sta_rx_cb(struct net80211_ebuf *arg, uint32_t arg1, uint32_t arg2)
{
    sta_input(g_ic.sta_vif, arg, arg1, arg2);
}
