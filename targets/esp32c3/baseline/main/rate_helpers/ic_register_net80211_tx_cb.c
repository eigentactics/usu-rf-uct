/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pp_register_net80211_tx_cb(uint32_t);

void ic_register_net80211_tx_cb(void *cb)
{
    if (cb != 0)
        (void)pp_register_net80211_tx_cb((uint32_t)(uintptr_t)cb);
}
