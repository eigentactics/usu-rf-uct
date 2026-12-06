/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_group_addr[8];
extern void esp_mesh_insert_group_addr(uint8_t *group, const uint8_t *addr);

uint32_t esp_mesh_set_group_id(uint32_t addr, uint32_t count)
{
    if (addr == 0 || count == 0)
        return UINT32_MAX;

    /* The original loop compares the count as a signed RV32 value. */
    if (count > INT32_MAX)
        return 0;

    for (uint32_t i = 0; i < count; ++i) {
        uint32_t entry = addr + i * UINT32_C(6);
        esp_mesh_insert_group_addr(s_mesh_group_addr,
                                   (const uint8_t *)(uintptr_t)entry);
    }

    return 0;
}
