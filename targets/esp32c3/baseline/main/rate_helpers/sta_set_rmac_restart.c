/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ieee80211_timer_process(uint32_t, uint32_t, uint32_t);

void sta_set_rmac_restart(void)
{
    ieee80211_timer_process(7u, 27u, 0u);
}
