/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int esp_mesh_get_layer(void);
extern uint32_t esp_mesh_ps_control_check_awake(uint32_t);

uint32_t esp_mesh_forward_check_active(uint32_t unused,
                                       uint32_t first_addr,
                                       uint32_t second_addr)
{
    (void)unused;
    (void)esp_mesh_get_layer();

    if (esp_mesh_ps_control_check_awake(11u) == 0u) {
        *(uint8_t *)(uintptr_t)first_addr = 0u;
        *(uint8_t *)(uintptr_t)second_addr = 1u;
    } else if (second_addr != 0u) {
        *(uint8_t *)(uintptr_t)second_addr = 0u;
    }

    return 0u;
}
