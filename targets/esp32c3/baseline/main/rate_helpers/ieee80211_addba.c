/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void addba_timeout_process(void *);

int ieee80211_addba(uint8_t *arg)
{
    uint32_t context;
    memcpy(&context, arg + 4, sizeof context);
    addba_timeout_process((void *)(uintptr_t)context);
    return 1;
}
