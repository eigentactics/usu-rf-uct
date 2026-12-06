/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void esp_wifi_deauthenticate_internal(uint8_t);

int esp_wifi_send_deauth_local(uint8_t *arg)
{
    esp_wifi_deauthenticate_internal(arg[0]);
    return 0;
}
