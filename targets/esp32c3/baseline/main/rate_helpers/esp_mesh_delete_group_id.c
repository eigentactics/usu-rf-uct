/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_group_addr[8];
extern void esp_mesh_delete_group_addr(void *group_list, const void *group_id);

uint32_t esp_mesh_delete_group_id(uint32_t group_ids, uint32_t count)
{
    if (group_ids == 0 || count == 0)
        return UINT32_MAX;

    for (int32_t i = 0; i < (int32_t)count; ++i) {
        uint32_t address = group_ids + (uint32_t)i * 6u;
        esp_mesh_delete_group_addr(s_mesh_group_addr,
                                   (const void *)(uintptr_t)address);
    }

    return 0;
}
