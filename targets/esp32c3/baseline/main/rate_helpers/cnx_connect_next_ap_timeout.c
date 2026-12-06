/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void ieee80211_timer_process(uint32_t, uint32_t, void *);

void cnx_connect_next_ap_timeout(void)
{
    ieee80211_timer_process(7u, 25u, NULL);
}
