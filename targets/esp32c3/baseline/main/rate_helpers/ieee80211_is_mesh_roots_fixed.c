/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern int mesh_roots_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint32_t mesh_roots_word __attribute__((__may_alias__));

uint32_t ieee80211_is_mesh_roots_fixed(uint32_t addr)
{
    if (addr == 0)
        return 0;

    const uint8_t *roots = wifi_vnd_ext_mesh_roots;
    if ((roots[16] & 1u) == 0)
        return 0;

    uint32_t entry = *(const mesh_roots_word *)(roots + 20);
    const unsigned count = roots[17];
    entry += 4u;

    for (unsigned i = 0; i < count; ++i, entry += 12u) {
        if (mesh_roots_memcmp((const void *)(uintptr_t)addr,
                              (const void *)(uintptr_t)entry, 6) == 0)
            return 1;
    }

    return 0;
}
