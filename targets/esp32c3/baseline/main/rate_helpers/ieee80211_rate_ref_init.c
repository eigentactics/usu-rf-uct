/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];

void ieee80211_rate_ref_init(void)
{
    volatile uint8_t *ic = g_ic;

    ic[465] = 1;
    ic[466] = 0;
    ic[468] = 0;
}
