/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_root_fixed;
extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_push_to_nwk_queue(void *message, uint32_t arg);

uint32_t esp_mesh_fix_root(uint32_t fixed)
{
    if (esp_mesh_is_nwk_inited() != 0) {
        _Alignas(8) struct {
            uint32_t command;
            uint8_t payload[188];
        } message;

        message.command = 38;
        message.payload[0] = (uint8_t)fixed;
        (void)esp_mesh_push_to_nwk_queue(&message, 0);
    } else {
        g_is_root_fixed = (uint8_t)fixed;
    }

    return 0;
}
