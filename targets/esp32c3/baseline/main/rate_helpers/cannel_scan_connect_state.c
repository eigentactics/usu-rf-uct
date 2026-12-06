/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"

extern uint8_t cannel_scan_connect_state_ic[] __asm__("g_ic");

void cannel_scan_connect_state(void)
{
    uint32_t flags;
    const uint32_t mask = NET80211_IC_F_SCAN_CONNECT_PENDING;

    memcpy(&flags,
           cannel_scan_connect_state_ic + offsetof(struct ieee80211com, flags),
           sizeof flags);
    if ((flags & mask) != 0) {
        flags &= ~mask;
        memcpy(cannel_scan_connect_state_ic +
                   offsetof(struct ieee80211com, flags),
               &flags, sizeof flags);
    }
}
