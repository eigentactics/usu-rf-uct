/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t esp_mesh_appie[64];
extern uint8_t s_is_probe_requested;
extern uint32_t s_recv_bcn_count;

extern void ieee80211_mesh_quick_get(void *, unsigned, void *);
extern void ieee80211_mesh_quick_set(void *, unsigned, const void *);
extern void *cnx_node_search(void *);
extern uint8_t *mesh_get_sub_ie(void *);
extern int probe_response_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static void *probe_response_appie_payload(void)
{
    uint32_t addr = (uint32_t)esp_mesh_appie[0]
                  | ((uint32_t)esp_mesh_appie[1] << 8)
                  | ((uint32_t)esp_mesh_appie[2] << 16)
                  | ((uint32_t)esp_mesh_appie[3] << 24);
    return (void *)(uintptr_t)(addr + 2u);
}

uint32_t esp_mesh_map_probe_response(void *probe, void *peer,
                                    uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (probe == NULL || peer == NULL)
        return UINT32_MAX;

    void *payload = probe_response_appie_payload();
    _Alignas(4) uint8_t fields[12];
    fields[1] = 0xa5;
    fields[2] = 0;
    fields[3] = 0;
    for (unsigned i = 4; i < 10; ++i)
        fields[i] = 0;

    ieee80211_mesh_quick_get(payload, 1, &fields[4]);
    ieee80211_mesh_quick_get(payload, 0, &fields[1]);
    ieee80211_mesh_quick_get(payload, 5, &fields[2]);
    ieee80211_mesh_quick_get(payload, 4, &fields[3]);

    if (probe_response_memcmp(&fields[4], (const uint8_t *)probe + 8, 6) != 0)
        return 103;
    if (fields[1] == 3)
        return UINT32_MAX;

    void *node = cnx_node_search(peer);
    if (node != NULL) {
        uint8_t *sub_ie = mesh_get_sub_ie(node);
        sub_ie[5] |= 1u;
        ieee80211_mesh_quick_set(probe_response_appie_payload(), 14, sub_ie + 5);
        ieee80211_mesh_quick_set(probe_response_appie_payload(), 20, peer);
    } else if (fields[2] != 0 && fields[2] == fields[3]) {
        return 5;
    }

    s_is_probe_requested = 1;
    s_recv_bcn_count = 0;
    return 0;
}
