/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t esp_mesh_appie[64];
extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);

uint32_t mesh_nwk_duty_master_is_root(void *addr, void *unused1,
                                     uint32_t unused2, uint32_t unused3)
{
    _Alignas(4) uint8_t root_addr[6] = {0};
    uint32_t appie_addr = (uint32_t)esp_mesh_appie[0]
                        | ((uint32_t)esp_mesh_appie[1] << 8)
                        | ((uint32_t)esp_mesh_appie[2] << 16)
                        | ((uint32_t)esp_mesh_appie[3] << 24);

    (void)unused1;
    (void)unused2;
    (void)unused3;

    ieee80211_mesh_quick_get((const void *)(uintptr_t)(appie_addr + 2u),
                             15u, root_addr);
    return (uint32_t)(memcmp(addr, root_addr, sizeof root_addr) == 0);
}
