/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t s_monitor_parent_config;
extern uint32_t esp_mesh_set_parent_monitor_config(uint16_t *config);

uint32_t mesh_disable_parent_switch_monitor(void)
{
    s_monitor_parent_config = 0;
    return esp_mesh_set_parent_monitor_config(&s_monitor_parent_config);
}
