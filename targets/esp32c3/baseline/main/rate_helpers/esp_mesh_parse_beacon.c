/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_is_root;
extern uint8_t s_mesh_parent_candidate[184];

extern void ieee80211_mesh_quick_get(uint32_t, uint32_t, void *);
extern void wifi_disconnect_process(uint32_t);
extern void esp_mesh_monitor_parent_ie(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t esp_mesh_is_same_router(uint32_t);
extern uint32_t esp_mesh_is_root_conflicts_allowed(void);
extern uint32_t mesh_check_conflict_beacon(uint32_t, void *, uint32_t);
extern void esp_mesh_parse_conflict_assoc_ie(uint32_t, void *, uint32_t);
extern void esp_mesh_parse_conflict_roots_ie(uint32_t, uint32_t, uint32_t);
extern void esp_mesh_monitor_vote_candidate_rssi(uint32_t, uint32_t, uint32_t);
extern void esp_mesh_monitor_parent_candidate_ie(uint32_t, uint32_t, uint32_t);

/* Retain the external call even for comparisons of a fixed length. */
extern int beacon_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static inline uint32_t load_le32(const void *src)
{
    const unsigned char *p = src;

    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_parse_beacon(uint32_t check_parent, uint32_t beacon_addr,
                               uint32_t parent_addr, uint32_t rx_info,
                               void *ies, uint32_t roots_info)
{
    if (beacon_addr == 0)
        return UINT32_MAX;

    uint32_t mesh_ie = load_le32(ies);
    _Alignas(4) unsigned char mesh_id[6] = {0};
    const void *beacon = (const void *)(uintptr_t)beacon_addr;

    if (mesh_ie != 0) {
        ieee80211_mesh_quick_get(load_le32(esp_mesh_appie) + 2u, 1, mesh_id);
        if (beacon_memcmp(mesh_id, (const void *)(uintptr_t)(mesh_ie + 8u),
                          6) != 0) {
            if (check_parent != 0 &&
                beacon_memcmp(beacon, (const void *)(uintptr_t)parent_addr,
                              6) == 0)
                wifi_disconnect_process(0);
            return 0;
        }
    }

    if (check_parent != 0 &&
        *(const unsigned char *)&g_mesh_is_root == 0) {
        if (beacon_memcmp(beacon, (const void *)(uintptr_t)parent_addr,
                          6) == 0) {
            esp_mesh_monitor_parent_ie(128, beacon_addr, mesh_ie, rx_info);
        } else if (beacon_memcmp(beacon, s_mesh_parent_candidate + 4, 6) == 0) {
            esp_mesh_monitor_parent_candidate_ie(beacon_addr, mesh_ie, rx_info);
        }
    }

    uint32_t same_router =
        esp_mesh_is_same_router(load_le32((unsigned char *)ies + 4));

    if (esp_mesh_is_root_conflicts_allowed() == 0 &&
        mesh_check_conflict_beacon(beacon_addr, ies, same_router == 1) == 0) {
        if (check_parent != 0)
            esp_mesh_parse_conflict_assoc_ie(beacon_addr, ies, rx_info);
        esp_mesh_parse_conflict_roots_ie(beacon_addr, load_le32(ies),
                                        roots_info);
    }

    if (same_router == 1)
        esp_mesh_monitor_vote_candidate_rssi(beacon_addr, mesh_ie, rx_info);

    return 0;
}
