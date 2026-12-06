/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t s_mesh_conflict_roots;

uint32_t esp_mesh_remove_conflict_root(void *addr, void *arg1,
                                      void *arg2, void *arg3)
{
    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (addr == NULL)
        return 0;

    uint8_t *roots = (uint8_t *)(uintptr_t)s_mesh_conflict_roots;
    if (roots == NULL)
        return 0;

    for (unsigned i = 0; i < 10; ++i) {
        uint8_t *slot = roots + 24 * i;
        uint8_t flags = slot[9];

        if ((flags & 1u) == 0 || memcmp(slot + 17, addr, 6) != 0)
            continue;

        slot[9] = (uint8_t)(flags & ~1u);
        roots[0] = (uint8_t)(roots[0] - 1u);
        for (unsigned j = 1; j <= 8; ++j)
            slot[j] = 0;
        break;
    }

    return 0;
}
