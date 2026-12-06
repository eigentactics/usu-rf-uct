/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"

extern uint8_t scan_connect_state_ic[] __asm__("g_ic");
extern int ppCheckTxIdle(uint32_t);
extern int scan_start(uint32_t, uint32_t, uint32_t, uint32_t);

void scan_connect_state(uint32_t *arg)
{
    uint32_t saved_arg = *arg;
    int tx_result = ppCheckTxIdle(1);
    uint32_t flags;

    memcpy(&flags,
           scan_connect_state_ic + offsetof(struct ieee80211com, flags),
           sizeof flags);
    if (tx_result == 0) {
        flags &= ~NET80211_IC_F_SCAN_CONNECT_PENDING;
        memcpy(scan_connect_state_ic + offsetof(struct ieee80211com, flags),
               &flags, sizeof flags);
        (void)scan_start(saved_arg, 3, 0, 0);
    } else {
        flags |= NET80211_IC_F_SCAN_CONNECT_PENDING;
        memcpy(scan_connect_state_ic + offsetof(struct ieee80211com, flags),
               &flags, sizeof flags);
    }
}
