/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern uint8_t g_80211_tx_rate_config[24];

void trc_set_80211_tx_rate_config(uint8_t ifx, const void *config)
{
    memcpy(g_80211_tx_rate_config + (size_t)ifx * 12u, config, 12u);
}
