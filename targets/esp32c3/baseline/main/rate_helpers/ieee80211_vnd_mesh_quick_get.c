/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_topology;

/* Keep both copies as calls to the external memcpy symbol. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

static uintptr_t mesh_appie_address(void)
{
    return (uintptr_t)esp_mesh_appie[0]
         | ((uintptr_t)esp_mesh_appie[1] << 8)
         | ((uintptr_t)esp_mesh_appie[2] << 16)
         | ((uintptr_t)esp_mesh_appie[3] << 24);
}

uint32_t ieee80211_vnd_mesh_quick_get(void *out, void *extra,
                                    void *unused2, void *unused3)
{
    uintptr_t appie;

    (void)unused2;
    (void)unused3;

    if (out == NULL)
        return 258u;

    appie = mesh_appie_address();
    if (appie == 0)
        return 258u;

    mesh_copy(out, (const void *)(appie + 2u), 58u);

    if (g_mesh_topology != 0 && extra != NULL) {
        appie = mesh_appie_address();
        mesh_copy(extra, (const void *)(appie + 60u), 4u);
    }

    return 0;
}
