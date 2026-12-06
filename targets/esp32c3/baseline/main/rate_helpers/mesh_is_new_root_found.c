/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];

extern void wifi_get_macaddr(uint32_t interface, uint8_t *mac);
extern void ieee80211_mesh_quick_get(const uint8_t *ie, uint32_t field,
                                    uint8_t *value);
extern uint32_t ieee80211_is_mesh_roots_announce(const uint8_t *ie,
                                                uint32_t flags);
extern uint32_t ieee80211_is_mesh_roots_yield(const uint8_t *addr);
extern uint32_t ieee80211_is_mesh_roots_fixed(const uint8_t *addr);
extern uint32_t ieee80211_is_mesh_roots_gone(const uint8_t *addr);

/* Keep comparisons as external calls rather than compiler builtins. */
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");

uint32_t mesh_is_new_root_found(uint32_t mode, uint32_t ie_addr,
                               uint32_t other_addr)
{
    if (mode > 3 || ie_addr == 0 || other_addr == 0)
        return 0;

    _Alignas(16) uint8_t current_root[6] = {0};
    _Alignas(8) uint8_t local_mac[6] = {0};

    wifi_get_macaddr(1, local_mac);

    const uint8_t *ie = (const uint8_t *)(uintptr_t)ie_addr;
    const uint8_t *root;

    switch (mode) {
    case 0: {
        uint32_t appie_addr = (uint32_t)esp_mesh_appie[0]
                            | ((uint32_t)esp_mesh_appie[1] << 8)
                            | ((uint32_t)esp_mesh_appie[2] << 16)
                            | ((uint32_t)esp_mesh_appie[3] << 24);

        ieee80211_mesh_quick_get(
            (const uint8_t *)(uintptr_t)(appie_addr + 2u), 15, current_root);

        root = ie + 4;
        if (mesh_memcmp(root, current_root, 6) == 0 ||
            mesh_memcmp(root, local_mac, 6) == 0 ||
            ieee80211_is_mesh_roots_announce(ie, 0) != 0 ||
            ieee80211_is_mesh_roots_yield(root) != 0 ||
            ieee80211_is_mesh_roots_fixed(root) != 0)
            return 0;
        break;
    }

    case 1: {
        const uint8_t *secondary = ie + 16;

        if (mesh_memcmp(local_mac, secondary, 6) == 0)
            return 0;

        root = ie + 4;
        if (mesh_memcmp((const void *)(uintptr_t)other_addr, root, 6) == 0 ||
            ieee80211_is_mesh_roots_yield(root) != 0 ||
            ieee80211_is_mesh_roots_fixed(root) != 0 ||
            ieee80211_is_mesh_roots_fixed(secondary) != 0 ||
            ieee80211_is_mesh_roots_gone(root) != 0)
            return 0;
        /* Retail then tests the secondary address (ie + 16), not root, again. */
        return (uint8_t)(ieee80211_is_mesh_roots_gone(secondary) ^ 1u);
    }

    case 3:
        root = ie + 4;
        if (mesh_memcmp(root, local_mac, 6) == 0 ||
            ieee80211_is_mesh_roots_gone(root) != 0)
            return 0;
        return (uint8_t)(ieee80211_is_mesh_roots_fixed(root) ^ 1u);

    default:
        return 0;
    }

    return (uint8_t)(ieee80211_is_mesh_roots_gone(root) ^ 1u);
}
