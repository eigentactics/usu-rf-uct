/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int ieee80211_ampdu_enable(void *arg, uint32_t value)
{
    (void)arg;
    return value < 6u;
}
