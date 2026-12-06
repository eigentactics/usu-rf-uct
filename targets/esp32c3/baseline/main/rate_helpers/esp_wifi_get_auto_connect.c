/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/nvs.h"

extern uint8_t *wifi_get_auto_connect_nvs __asm__("g_wifi_nvs");
extern int wifi_init_completed(void);

int esp_wifi_get_auto_connect(uint8_t *auto_connect)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (auto_connect == NULL)
        return 0x102;

    *auto_connect = (uint8_t)(
        wifi_get_auto_connect_nvs[offsetof(struct wifi_nvs, auto_conn)] != 0);
    return 0;
}
