/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/nvs.h"

extern uint8_t *wifi_get_mode_nvs __asm__("g_wifi_nvs");
extern int wifi_init_completed(void);
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);

int esp_wifi_get_mode(uint32_t *mode)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (!mode)
        return 0x0102;

    (void)wifi_api_lock();
    *mode = (uint32_t)wifi_get_mode_nvs[offsetof(struct wifi_nvs, opmode)];
    (void)wifi_api_unlock();

    return 0;
}
