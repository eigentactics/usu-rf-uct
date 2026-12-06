/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern uint8_t g_is_root_fixed;
extern uint8_t s_mesh_rcandidate[10];
extern void *g_mesh_chain;

extern void esp_mesh_send_event_internal(uint32_t, void *, uint32_t);
extern void mesh_set_root_candidate_ie(uint32_t, uint32_t, uint32_t, uint32_t);
extern void esp_wifi_vnd_mesh_set(uint8_t *, void **);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t mesh_nwk_process_rootless(uint32_t rootless)
{
    volatile uint8_t *ie = g_mesh_ie;

    if (((ie[30] >> 3) & 1u) == rootless)
        return 0;

    uint8_t event_data = (uint8_t)rootless;
    esp_mesh_send_event_internal(20, &event_data, 1);

    uint8_t flags = ie[30];
    ie[30] = (uint8_t)((flags & 0xf7u) | (rootless != 0 ? 8u : 0u));

    if (*(volatile uint8_t *)&g_is_root_fixed == 0) {
        *(volatile alias_u32 *)(s_mesh_rcandidate + 4) = 0;
        *(volatile alias_u32 *)(s_mesh_rcandidate + 0) = 0;
        *(volatile alias_u16 *)(s_mesh_rcandidate + 8) = 0;
        ((volatile uint8_t *)s_mesh_rcandidate)[6] = 0x88;

        mesh_set_root_candidate_ie(0, 0, 0, 0);
        mesh_set_root_candidate_ie(0, 0, 0, 1);

        ie[46] = 0;
        ie[47] = 0;
        ie[48] = 0;
        ie[49] = 0;
        ie[45] = 0;
    }

    esp_wifi_vnd_mesh_set(g_mesh_ie, &g_mesh_chain);
    return 0;
}
