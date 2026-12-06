/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_self_organized;

uint32_t esp_mesh_get_self_organized(void)
{
    return *(const volatile unsigned char *)&g_mesh_self_organized;
}
