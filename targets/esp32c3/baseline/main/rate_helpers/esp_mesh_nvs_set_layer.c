/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_is_root_fixed;
extern void *mesh_nvs_settings;
extern uint32_t esp_mesh_nvs_operate(void *);

uint32_t esp_mesh_nvs_set_layer(uint32_t layer)
{
    if ((uint8_t)g_mesh_is_root == 0 || g_is_root_fixed != 0)
        layer = 0;

    const unsigned char *settings =
        (const unsigned char *)&mesh_nvs_settings;
    uint32_t current_layer =
        (uint32_t)settings[0] | ((uint32_t)settings[1] << 8);

    if (current_layer == layer)
        return 0;

    struct {
        uint32_t operation;
        uint16_t layer;
    } request;

    request.operation = 0;
    request.layer = (uint16_t)layer;
    return esp_mesh_nvs_operate(&request);
}
