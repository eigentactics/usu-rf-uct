/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ieee80211_timer_process(uint32_t, uint32_t, void *);

void cnx_handshake_timeout(void)
{
    ieee80211_timer_process(7u, 6u, (void *)0);
}
