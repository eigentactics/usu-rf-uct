/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t esp_mesh_appie[64];
extern uint32_t s_recv_bcn_count;
extern uint8_t s_is_probe_requested;

extern void ieee80211_mesh_quick_get(const uint8_t *ie, unsigned field,
                                     uint8_t *out);
extern uint32_t esp_mesh_is_root_conflicts_allowed(void);
extern uint32_t mesh_get_vnd_roots_len(void);
extern void ieee80211_hostapd_beacon_txcb(uint32_t arg);

uint32_t esp_mesh_map_stop_beacon(void)
{
    const uint8_t *ie;
    uint8_t fields[3] = {0xa5, 0, 0};

    memcpy(&ie, esp_mesh_appie, sizeof ie);
    ie += 2;

    ieee80211_mesh_quick_get(ie, 14, &fields[1]);
    ieee80211_mesh_quick_get(ie, 0, &fields[0]);
    ieee80211_mesh_quick_get(ie, 5, &fields[2]);

    if (fields[0] == 0) {
        s_recv_bcn_count = 0;
    } else if (fields[0] == 2 && fields[2] == 0 &&
               esp_mesh_is_root_conflicts_allowed() != 0) {
        uint32_t count = s_recv_bcn_count + 1u;
        s_recv_bcn_count = count;
        if (s_is_probe_requested != 0 && (int32_t)count > 100)
            s_is_probe_requested = 0;
    }

    if ((fields[1] & 2u) != 0)
        return 0;

    uint32_t stop = (fields[0] == 3);
    uint32_t roots_len = mesh_get_vnd_roots_len();
    if (roots_len != 0 || !stop)
        return 0;

    ieee80211_hostapd_beacon_txcb(roots_len);
    return 1;
}
