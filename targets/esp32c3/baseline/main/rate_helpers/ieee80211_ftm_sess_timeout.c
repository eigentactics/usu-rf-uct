/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void ieee80211_ftm_sess_timeout_process(void *);

int ieee80211_ftm_sess_timeout(uint8_t *arg)
{
    uintptr_t context;
    memcpy(&context, arg + 4, sizeof context);
    ieee80211_ftm_sess_timeout_process((void *)context);
    return 1;
}
