/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/timer.h"

extern void ieee80211_timer_process(uint32_t, uint32_t, void *);

void sta_assoc_comeback(void)
{
    ieee80211_timer_process(7u, NET80211_TIMER_STA_RETRY_ASSOC, (void *)0);
}
