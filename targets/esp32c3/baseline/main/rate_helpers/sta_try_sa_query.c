/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ieee80211_timer_process(uint32_t, uint32_t, void *);

void sta_try_sa_query(void)
{
    ieee80211_timer_process(7u, 14u, (void *)0);
}
