/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_root_conflicts_allowed;

uint8_t esp_mesh_is_root_conflicts_allowed(void)
{
    return g_mesh_root_conflicts_allowed;
}
