/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t s_mesh_conflict_roots;

/* Keep memcmp as an external call even if the compiler inlines the builtin. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");

uint32_t esp_mesh_find_conflict_root(void *addr, void *unused1,
                                     void *unused2, void *unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (addr == NULL)
        return UINT32_MAX;

    uint32_t roots = s_mesh_conflict_roots;
    if (roots == 0)
        return UINT32_MAX;

    const unsigned char *base = (const unsigned char *)(uintptr_t)roots;

    for (uint32_t i = 0; i < 10; ++i) {
        const unsigned char *entry = base + 24u * i;
        if ((entry[9] & 1u) != 0 && mesh_memcmp(entry + 17, addr, 6) == 0)
            return i;
    }

    return UINT32_MAX;
}
