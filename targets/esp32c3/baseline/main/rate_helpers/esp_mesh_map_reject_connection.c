/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t esp_mesh_appie[64];

extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);
extern uint32_t cnx_node_search(uint32_t);
extern uint32_t ieee80211_vnd_mesh_fully_associated(uint32_t);
extern int mesh_reject_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static const void *mesh_reject_quick_ie(void)
{
    uint32_t addr = (uint32_t)esp_mesh_appie[0]
                  | ((uint32_t)esp_mesh_appie[1] << 8)
                  | ((uint32_t)esp_mesh_appie[2] << 16)
                  | ((uint32_t)esp_mesh_appie[3] << 24);

    return (const void *)(uintptr_t)(addr + 2u);
}

uint32_t esp_mesh_map_reject_connection(uint32_t request, uint32_t node)
{
    if (request == 0 || node == 0)
        return 0;

    _Alignas(4) uint8_t scratch[10] = { [2] = 0xa5 };
    uint8_t *type = &scratch[2];
    uint8_t *assoc = &scratch[3];
    uint8_t *addr = &scratch[4];

    ieee80211_mesh_quick_get(mesh_reject_quick_ie(), 1, addr);
    if (mesh_reject_memcmp(addr, (const void *)(uintptr_t)(request + 8u), 6) != 0)
        return 103;

    if (cnx_node_search(node) == 0) {
        ieee80211_mesh_quick_get(mesh_reject_quick_ie(), 4, assoc);
        if (ieee80211_vnd_mesh_fully_associated(*assoc) != 0)
            return 5;
    }

    ieee80211_mesh_quick_get(mesh_reject_quick_ie(), 0, type);
    switch (*type) {
    case 0:
        return 101;
    case 3:
        return 102;
    default:
        return 0;
    }
}
