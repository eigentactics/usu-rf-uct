/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_wifi_event_mask;

int wifi_set_event_mask(void *arg)
{
    uint32_t mask;
    memcpy(&mask, (const unsigned char *)arg + 12, sizeof mask);
    g_wifi_event_mask = mask;
    return 0;
}
