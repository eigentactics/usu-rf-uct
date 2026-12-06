/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_wifi_connected;
extern uint8_t g_is_wifi_disconnecting;
extern uint8_t g_mesh_ext_cfg[208];

extern int32_t esp_wifi_disconnect(void);
extern uint32_t mesh_encrypt_ie_plain_key(uint32_t key, uint8_t *cfg);

uint32_t mesh_set_ie_crypto_key(uint32_t key)
{
    if (g_is_wifi_connected && esp_wifi_disconnect() == 0)
        g_is_wifi_disconnecting = 1;

    return mesh_encrypt_ie_plain_key(key, g_mesh_ext_cfg + 6);
}
