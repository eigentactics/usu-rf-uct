/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void ieee80211_ampdu_age_all(void *);

int ieee80211_ampdu_age_handle(uint8_t *arg)
{
    uint32_t addr;
    memcpy(&addr, arg + 4, sizeof addr);
    ieee80211_ampdu_age_all((void *)(uintptr_t)addr);
    return 1;
}
