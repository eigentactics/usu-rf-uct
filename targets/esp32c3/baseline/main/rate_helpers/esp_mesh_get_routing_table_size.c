/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t esp_mesh_get_total_children_num(void);

uint32_t esp_mesh_get_routing_table_size(void)
{
    if (g_is_mesh_started == 0)
        return 0;

    return esp_mesh_get_total_children_num() + 1u;
}
