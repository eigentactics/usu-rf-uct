/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t s_mesh_conflict_roots;
extern uint8_t wifi_vnd_ext_mesh_roots[32];

extern int mesh_root_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void esp_mesh_remove_conflict_root(const uint8_t *, unsigned,
                                          const char *);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t _mesh_roots_process_conflict_table(uint32_t mode)
{
    const uintptr_t table = s_mesh_conflict_roots;
    if (table == 0)
        return 0;

    const uintptr_t fixed_base = load_le32(wifi_vnd_ext_mesh_roots + 20);
    const uintptr_t gone_base = load_le32(wifi_vnd_ext_mesh_roots + 28);
    const unsigned fixed_count = mode == 2 ? wifi_vnd_ext_mesh_roots[17] : 0;
    const unsigned gone_count = mode == 3 ? wifi_vnd_ext_mesh_roots[25] : 0;

    for (unsigned i = 0; i < 10; ++i) {
        const uintptr_t entry = table + 24u * i;
        const volatile uint8_t *const flags =
            (const volatile uint8_t *)(entry + 9u);
        const uint8_t *const addr = (const uint8_t *)(entry + 17u);

        for (unsigned j = 0; j < fixed_count; ++j) {
            if ((*flags & 1u) &&
                mesh_root_memcmp(addr,
                                 (const void *)(fixed_base + 4u + 12u * j),
                                 6) == 0)
                esp_mesh_remove_conflict_root(addr, 1492, "recv fixed");
        }

        for (unsigned j = 0; j < gone_count; ++j) {
            if ((*flags & 1u) &&
                mesh_root_memcmp(addr,
                                 (const void *)(gone_base + 4u + 12u * j),
                                 6) == 0)
                esp_mesh_remove_conflict_root(addr, 1500, "recv gone");
        }
    }

    return 0;
}
