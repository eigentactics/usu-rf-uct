/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/nvs.h"

extern uint8_t *wifi_get_band_mode_nvs __asm__("g_wifi_nvs");
extern int wifi_init_completed(void);
extern int wifi_api_lock(void);
extern int wifi_api_unlock(void);

int esp_wifi_get_band_mode(uint32_t *band_mode)
{
    uint32_t mode;

    if (!wifi_init_completed())
        return 0x3001;

    if (band_mode == 0)
        return 0x102;

    (void)wifi_api_lock();
    memcpy(&mode,
           wifi_get_band_mode_nvs + offsetof(struct wifi_nvs, band_mode),
           sizeof mode);
    *band_mode = mode;
    (void)wifi_api_unlock();

    return 0;
}
