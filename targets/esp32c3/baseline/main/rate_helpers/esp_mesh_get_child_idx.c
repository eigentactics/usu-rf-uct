/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t g_mesh_conn[712];

/* Use the external symbol even when the compiler can inline memcmp. */
extern int mesh_child_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint16_t mesh_u16_alias __attribute__((__may_alias__));
typedef uint32_t mesh_u32_alias __attribute__((__may_alias__));

uint32_t esp_mesh_get_child_idx(uint32_t addr)
{
    if (addr == 0)
        return UINT32_MAX;

    const void *key = (const void *)(uintptr_t)addr;

    for (uint32_t i = 0; i < 10; ++i) {
        const uint8_t *entry = g_mesh_conn + 64 * i;
        if ((*(const volatile mesh_u16_alias *)(entry + 6) & 1u) == 0)
            continue;

        if (mesh_child_memcmp(key, entry, 6) == 0)
            return i;

        struct {
            uint32_t first_four;
            uint16_t last_two;
        } alternate;

        alternate.first_four = *(const volatile mesh_u32_alias *)entry;
        alternate.last_two = *(const volatile mesh_u16_alias *)(entry + 4);
        unsigned char *bytes = (unsigned char *)&alternate;
        bytes[5] = (unsigned char)(bytes[5] + 1u);

        if (mesh_child_memcmp(key, &alternate, 6) == 0)
            return i;
    }

    return UINT32_MAX;
}
