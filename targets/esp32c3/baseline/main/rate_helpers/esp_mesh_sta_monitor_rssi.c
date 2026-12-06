/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t esp_mesh_appie[64] __attribute__((aligned(4)));
extern uint8_t s_mesh_parent_candidate[184];

extern void esp_mesh_get_router_bssid(void *);
extern void ieee80211_mesh_quick_get(void *, unsigned, void *);
extern void ieee80211_mesh_quick_set(void *, unsigned, void *);
extern int mesh_rssi_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static uint8_t *mesh_appie_payload(void)
{
    uint8_t *ie;
    __builtin_memcpy(&ie, esp_mesh_appie, sizeof ie);
    return ie + 2;
}

uint32_t esp_mesh_sta_monitor_rssi(void *bssid, void *unused, uint32_t rssi)
{
    (void)unused;

    if (bssid == NULL)
        return UINT32_MAX;

    _Alignas(4) uint8_t router_bssid[6] = {0};
    _Alignas(4) uint8_t bssid_15[6] = {0};
    _Alignas(4) uint8_t bssid_17[6] = {0};
    uint8_t mode = UINT8_MAX;

    esp_mesh_get_router_bssid(router_bssid);
    if (mesh_rssi_memcmp(bssid, router_bssid, sizeof router_bssid) == 0) {
        uint8_t *payload = mesh_appie_payload();
        int8_t stored_rssi;

        ieee80211_mesh_quick_get(payload, 13, &stored_rssi);
        if ((uint32_t)(int32_t)stored_rssi != rssi) {
            *(uint8_t *)&stored_rssi = (uint8_t)rssi;
            ieee80211_mesh_quick_set(payload, 13, &stored_rssi);

            payload = mesh_appie_payload();
            ieee80211_mesh_quick_get(payload, 0, &mode);
            if (mode == 1)
                ieee80211_mesh_quick_set(payload, 16, &stored_rssi);
        }
        return 3;
    }

    if (s_mesh_parent_candidate[0] != 0 &&
        mesh_rssi_memcmp(bssid, s_mesh_parent_candidate + 4, 6) == 0)
        return 2;

    uint8_t *payload = mesh_appie_payload();
    ieee80211_mesh_quick_get(payload, 15, bssid_15);
    ieee80211_mesh_quick_get(payload, 17, bssid_17);

    if (mesh_rssi_memcmp(bssid, bssid_15, sizeof bssid_15) == 0)
        return 4;
    return mesh_rssi_memcmp(bssid, bssid_17, sizeof bssid_17) == 0 ? 4u : 0u;
}
