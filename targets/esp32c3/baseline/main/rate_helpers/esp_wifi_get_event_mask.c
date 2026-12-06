/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_wifi_event_mask;
extern int wifi_init_completed(void);

int esp_wifi_get_event_mask(uint32_t *mask)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (mask == NULL)
        return 0x102;

    *mask = g_wifi_event_mask;
    return 0;
}
