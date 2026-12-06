/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_80211_tx_rate[2];

void trc_set_80211_tx_rate(uint8_t index, uint32_t rate)
{
    g_80211_tx_rate[index] = rate;
}
