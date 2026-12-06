/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_self_organized;
extern uint8_t g_is_wifi_connecting;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_is_wifi_disconnecting;

extern void esp_wifi_vnd_mesh_set(uint8_t *ie, void **chain);
extern int32_t esp_wifi_disconnect(void);
extern void esp_mesh_clear_parent_clone(void)
    __asm__("esp_mesh_clear_parent.constprop.0.isra.0");
extern void esp_mesh_push_to_nwk_queue(void *message, uint32_t wait);

uint32_t esp_mesh_parent_reselect(void)
{
    uint32_t message[46];
    volatile unsigned char *const is_root =
        (volatile unsigned char *)&g_mesh_is_root;
    const volatile unsigned char *const self_organized =
        (const volatile unsigned char *)&g_mesh_self_organized;

    memset(message, 0, sizeof message);

    if (g_mesh_ie[7] != 0 && *is_root == 0) {
        g_mesh_ie[7] = 0;
        esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    }

    if (*self_organized != 0) {
        *is_root = 0;

        if (g_is_wifi_connecting != 0 && g_is_wifi_connected == 0) {
            esp_mesh_clear_parent_clone();
            g_is_wifi_disconnecting = 1;
        } else {
            int32_t status = esp_wifi_disconnect();
            esp_mesh_clear_parent_clone();

            if (status == 0) {
                g_is_wifi_disconnecting = 1;
            } else {
                message[0] = 6;
                esp_mesh_push_to_nwk_queue(message, 0);
            }
        }
    }

    return 0;
}
