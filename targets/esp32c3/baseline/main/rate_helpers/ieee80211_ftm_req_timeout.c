/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void ieee80211_ftm_req_timeout_process(void *);

int ieee80211_ftm_req_timeout(uint8_t *arg)
{
    uint32_t value;
    memcpy(&value, arg + 4, sizeof value);
    ieee80211_ftm_req_timeout_process((void *)(uintptr_t)value);
    return 1;
}
