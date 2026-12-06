/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t esp_mesh_appie[64];
extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);

uint32_t mesh_is_ie_ignored(void *unused0, void *arg1,
                            uint32_t unused2, uint32_t unused3)
{
    _Alignas(4) uint8_t scratch[10] = {0, 0, 0, 0xa5, 0, 0, 0, 0, 0, 0};
    const uint8_t *record = arg1;
    uint32_t appie_addr = (uint32_t)esp_mesh_appie[0]
                        | ((uint32_t)esp_mesh_appie[1] << 8)
                        | ((uint32_t)esp_mesh_appie[2] << 16)
                        | ((uint32_t)esp_mesh_appie[3] << 24);
    const void *ie = (const void *)(uintptr_t)(appie_addr + 2u);

    (void)unused0;
    (void)unused2;
    (void)unused3;

    ieee80211_mesh_quick_get(ie, 14, &scratch[2]);
    ieee80211_mesh_quick_get(ie, 0, &scratch[3]);
    if (scratch[3] == 1 && (scratch[2] & 0x40u) != 0)
        return 1;

    ieee80211_mesh_quick_get(ie, 1, &scratch[4]);
    if (memcmp(record + 8, &scratch[4], 6) != 0)
        return 1;

    return (record[30] >> 6) & 1u;
}
