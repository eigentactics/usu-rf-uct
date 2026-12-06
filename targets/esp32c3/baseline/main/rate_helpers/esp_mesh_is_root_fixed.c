/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_root_fixed;

uint32_t esp_mesh_is_root_fixed(void)
{
    return g_is_root_fixed;
}
