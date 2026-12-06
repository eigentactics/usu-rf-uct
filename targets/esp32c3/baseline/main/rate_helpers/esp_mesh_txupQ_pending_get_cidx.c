/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t mesh_conn_leave[712];

uint32_t esp_mesh_txupQ_pending_get_cidx(uint32_t addr)
{
    if (addr == 0)
        return UINT32_MAX;

    const void *key = (const void *)(uintptr_t)addr;

    for (uint32_t i = 0; i < 10; ++i) {
        const uint8_t *entry = mesh_conn_leave + 64u * i;

        if (entry[16] == 0)
            continue;

        if (memcmp(key, entry, 6) == 0)
            return i;

        uint8_t alternate[6] = {
            entry[0], entry[1], entry[2], entry[3], entry[4],
            (uint8_t)(entry[5] + 1u)
        };

        if (memcmp(key, alternate, 6) == 0)
            return i;
    }

    return UINT32_MAX;
}
