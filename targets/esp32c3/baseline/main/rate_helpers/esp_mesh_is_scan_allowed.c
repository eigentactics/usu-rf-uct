/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_self_organized;
extern uint8_t s_mesh_scan_req;
extern uint8_t s_mesh_scan_done;

uint32_t esp_mesh_is_scan_allowed(void)
{
    if (*(const volatile unsigned char *)&g_mesh_self_organized != 0)
        return 0;

    if (*(const volatile uint8_t *)&s_mesh_scan_req == 0)
        return 1;

    return *(const volatile uint8_t *)&s_mesh_scan_done;
}
