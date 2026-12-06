/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t config_is_cache_tx_buf_enabled(uint32_t);
extern void *g_net80211_tx_func;

uint32_t pp_process_hmac_waiting_txq(uint32_t arg)
{
    uint32_t result = config_is_cache_tx_buf_enabled(arg);

    if (result == 0)
        return result;

    return ((uint32_t (*)(uint32_t))g_net80211_tx_func)(result);
}
