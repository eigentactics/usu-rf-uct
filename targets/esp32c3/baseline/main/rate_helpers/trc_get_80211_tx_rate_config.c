/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern uint8_t g_80211_tx_rate_config[24];

void trc_get_80211_tx_rate_config(uint8_t index, void *out)
{
    memcpy(out, g_80211_tx_rate_config + (size_t)index * 12, 12);
}
