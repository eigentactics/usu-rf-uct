/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_net80211_tx_func;

uint32_t pp_register_net80211_tx_cb(uint32_t callback)
{
    g_net80211_tx_func = (void *)(uintptr_t)callback;
    return 1u;
}
