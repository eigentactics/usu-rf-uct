/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_wifi_connected;
extern uint8_t g_is_wifi_disconnecting;
extern int32_t esp_wifi_disconnect(void);
extern uint32_t esp_mesh_set_ie_crypto_funcs_internal(uint32_t);

uint32_t mesh_set_ie_crypto_funcs(uint32_t funcs)
{
    if (g_is_wifi_connected != 0 && esp_wifi_disconnect() == 0)
        g_is_wifi_disconnecting = 1;

    return esp_mesh_set_ie_crypto_funcs_internal(funcs);
}
