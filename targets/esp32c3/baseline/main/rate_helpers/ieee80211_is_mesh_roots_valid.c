/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t esp_mesh_appie[64];

extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);
extern int mesh_roots_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static inline uint32_t mesh_roots_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static uint32_t mesh_roots_valid_impl(uint32_t, uint32_t, int32_t)
    __asm__("mesh_roots_valid_impl") __attribute__((used, noinline));

static uint32_t mesh_roots_valid_impl(uint32_t kind, uint32_t addr,
                                     int32_t threshold)
{
    if (addr == 0)
        return 0;

    const uint8_t *mac = (const uint8_t *)(uintptr_t)addr;
    const uint8_t *slot = wifi_vnd_ext_mesh_roots + (kind << 3);
    uint32_t count = slot[1];
    uint32_t record_addr = mesh_roots_load_le32(slot + 4);

    if (kind == 0) {
        _Alignas(4) uint8_t local_mac[6] = {0};
        uint32_t appie_addr = mesh_roots_load_le32(esp_mesh_appie);
        ieee80211_mesh_quick_get(
            (const void *)(uintptr_t)(appie_addr + 2u), 15, local_mac);

        for (uint32_t i = 0; i != count; ++i) {
            if (mesh_roots_memcmp(mac, local_mac, 6) == 0)
                return 1;
        }
    } else if (kind == 1) {
        if (count == 0)
            return 1;
        count = slot[0] & 1u;
    }

    for (uint32_t i = 0; i != count; ++i, record_addr += 12u) {
        const uint8_t *record = (const uint8_t *)(uintptr_t)record_addr;
        if (mesh_roots_memcmp(mac, record + 4, 6) == 0) {
            int32_t value = (int32_t)((uint32_t)record[0]
                                  | ((uint32_t)record[1] << 8));
            if (value >= threshold)
                return 0;
        }
    }
    return 1;
}

/* The machine-code entry reads a2 despite the two-argument declaration.
   Forward the incoming registers unchanged to the implementation. */
__attribute__((naked))
uint32_t ieee80211_is_mesh_roots_valid(uint32_t kind, uint32_t addr)
{
    __asm__("tail mesh_roots_valid_impl");
}
