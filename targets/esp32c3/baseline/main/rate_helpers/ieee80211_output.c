/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ieee80211_output_do(uint32_t, void *, uint32_t, uint32_t, void *);

int ieee80211_output(uint32_t arg0, void *arg1, uint32_t arg2)
{
    return ieee80211_output_do(arg0, arg1, arg2, 2u, (void *)0);
}
