/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint16_t g_mesh_max_layer;

extern int mesh_roots_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

uint32_t mesh_roots_process_fixed(uint32_t address)
    __asm__("_mesh_roots_process_fixed.part.0");

uint32_t mesh_roots_process_fixed(uint32_t address)
{
    const unsigned int count = wifi_vnd_ext_mesh_roots[17];
    if (count == 0 || address == 0)
        return address;

    const uint16_t layer = (uint16_t)(g_mesh_max_layer - 1u);
    const uint8_t *slot = wifi_vnd_ext_mesh_roots + 20;
    const uint32_t base = (uint32_t)slot[0]
                        | ((uint32_t)slot[1] << 8)
                        | ((uint32_t)slot[2] << 16)
                        | ((uint32_t)slot[3] << 24);
    const void *key = (const void *)(uintptr_t)address;
    int result = 0;

    for (unsigned int i = 0; i < count; ++i) {
        uint8_t *entry = (uint8_t *)(uintptr_t)(base + 12u * i);
        result = mesh_roots_memcmp(entry + 4, key, 6);
        if (result == 0) {
            entry[0] = (uint8_t)layer;
            entry[1] = (uint8_t)(layer >> 8);
        }
    }

    return (uint32_t)result;
}
