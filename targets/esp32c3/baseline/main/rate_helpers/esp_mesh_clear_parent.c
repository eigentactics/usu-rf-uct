/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_is_parent_set;
extern uint32_t esp_mesh_clear_parent_part_0(void)
    __asm__("esp_mesh_clear_parent.part.0");

uint32_t esp_mesh_clear_parent(void)
{
    if (s_is_parent_set == 0)
        return 0;

    return esp_mesh_clear_parent_part_0();
}
