/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");

uint32_t mesh_nwk_find_conflict_roots(void *, void *, uint32_t, uint32_t)
    __asm__("mesh_nwk_find_conflict_roots.part.0");

uint32_t mesh_nwk_find_conflict_roots(void *addr, void *roots,
                                     uint32_t unused2, uint32_t unused3)
{
    unsigned char *base = roots;
    (void)unused2;
    (void)unused3;

    for (uint32_t i = 0; i < 10; ++i) {
        unsigned char *entry = base + 1 + 7 * i;
        unsigned char flags = entry[0];

        if ((flags & 0x04u) != 0 && mesh_memcmp(entry + 1, addr, 6) == 0) {
            entry[0] = (unsigned char)(flags & ~0x04u);
            base[0] = (unsigned char)(base[0] - 1u);
            return i;
        }
    }

    return UINT32_MAX;
}
