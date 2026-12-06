/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int esp_wifi_set_appie_internal(uint8_t, uint8_t *, uint16_t, uint8_t);

int esp_wifi_unset_appie_internal(uint8_t type)
{
    return esp_wifi_set_appie_internal(type, NULL, 0, 0);
}
