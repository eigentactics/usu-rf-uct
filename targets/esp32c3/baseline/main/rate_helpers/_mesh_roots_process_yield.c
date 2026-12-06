/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];

extern void _mesh_reset_window_open_time(uint32_t, uint32_t, uint32_t);
extern void esp_mesh_remove_conflict_root(const uint8_t *, uint32_t,
                                          const char *);

/* Keep the comparisons as calls to the external memcmp symbol. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static const uint8_t *byte_address(uint32_t address)
{
    return (const uint8_t *)(uintptr_t)address;
}

uint32_t _mesh_roots_process_yield(uint32_t mode)
{
    uint8_t *const roots = wifi_vnd_ext_mesh_roots;

    if ((roots[8] & 1u) == 0)
        return 0;

    const uint32_t base = load_le32(roots + 12);
    const uint32_t fixed = load_le32(roots + 20);
    const uint32_t gone = load_le32(roots + 28);

    if (mode == 2) {
        const unsigned count = roots[17];
        const uint8_t *const first = byte_address(base + 4u);
        const uint8_t *const second = byte_address(base + 16u);
        uint32_t entry = fixed + 4u;

        for (unsigned i = 0; i < count; ++i, entry += 12u) {
            const uint8_t *const addr = byte_address(entry);

            if (mesh_memcmp(addr, first, 6) == 0 ||
                mesh_memcmp(addr, second, 6) == 0) {
                roots[8] &= 0xfeu;
                _mesh_reset_window_open_time(2, 0, 1422);
                esp_mesh_remove_conflict_root(addr, 1423, "recv fixed");
            }
        }
    } else if (mode == 3) {
        const unsigned count = roots[25];
        const uint8_t *const first = byte_address(base + 4u);
        const uint8_t *const second = byte_address(base + 16u);
        uint32_t entry = gone + 4u;

        for (unsigned i = 0; i < count; ++i, entry += 12u) {
            const uint8_t *const addr = byte_address(entry);

            if (mesh_memcmp(addr, first, 6) == 0 ||
                mesh_memcmp(addr, second, 6) == 0) {
                roots[8] &= 0xfeu;
                _mesh_reset_window_open_time(3, 0, 1453);

                if (mesh_memcmp(addr, second, 6) == 0) {
                    esp_mesh_remove_conflict_root(first, 1459, "recv gone");
                    esp_mesh_remove_conflict_root(second, 1460, "recv gone");
                } else {
                    esp_mesh_remove_conflict_root(first, 1462, "recv gone");
                }
            }
        }
    }

    return 0;
}
