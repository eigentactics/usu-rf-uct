/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int wifi_init_completed(void);
extern int wifi_api_lock(void);
extern uint32_t chm_get_current_band(void);
extern int wifi_api_unlock(void);

int esp_wifi_get_band(uint32_t *band)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (band == NULL)
        return 0x102;

    (void)wifi_api_lock();
    *band = chm_get_current_band();
    (void)wifi_api_unlock();

    return 0;
}
