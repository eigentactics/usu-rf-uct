/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int wifi_init_completed(void);
extern uint32_t pm_get_sleep_type(void);

int esp_wifi_get_ps(uint32_t *ps)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (!ps)
        return 0x102;

    *ps = pm_get_sleep_type();
    return 0;
}
