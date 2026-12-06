/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t s_mesh_group_addr[8];

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_is_my_group(void *addr, void *unused_ptr,
                              uint32_t unused_2, uint32_t unused_3)
{
    const uint32_t count = load_le32(s_mesh_group_addr);
    const uint32_t base = load_le32(s_mesh_group_addr + 4);

    (void)unused_ptr;
    (void)unused_2;
    (void)unused_3;

    if (count > INT32_MAX)
        return 0;

    for (uint32_t i = 0; i < count; ++i) {
        const uint32_t entry = base + i * UINT32_C(6);
        if (memcmp((const void *)(uintptr_t)entry, addr, 6) == 0)
            return 1;
    }

    return 0;
}
