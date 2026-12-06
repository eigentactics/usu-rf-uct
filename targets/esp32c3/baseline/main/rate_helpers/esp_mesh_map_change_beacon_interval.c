/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

_Alignas(4) extern uint8_t esp_mesh_appie[64];
extern uint32_t g_mesh_init_ps_type;

extern int32_t esp_wifi_get_beacon_interval(uint32_t *interval);
extern int32_t esp_wifi_set_beacon_interval(uint32_t interval);
extern void ieee80211_mesh_quick_get(const void *ie, uint32_t field,
                                    void *value);
extern uint32_t esp_mesh_is_roots_found(void);
extern void wifi_mesh_event_post(uint32_t event_id, const void *data,
                                 uint32_t size);

uint32_t esp_mesh_map_change_beacon_interval(uint32_t interval)
{
    uint32_t current = 0;
    if (esp_wifi_get_beacon_interval(&current) == 0 && current == interval)
        return 0;

    int32_t threshold = g_mesh_init_ps_type != 0 ? 300 : 1000;
    uint8_t flags = 0;
    if ((int32_t)interval >= threshold) {
        uintptr_t ie;
        __builtin_memcpy(&ie, esp_mesh_appie, sizeof ie);
        ieee80211_mesh_quick_get((const void *)(ie + 2u), 14u, &flags);

        if ((flags & 0x20u) != 0 || esp_mesh_is_roots_found() != 0)
            return 0;
    }

    (void)esp_wifi_set_beacon_interval(interval);

    struct {
        uint32_t reserved;
        uint16_t interval;
    } event = {0, (uint16_t)interval};

    wifi_mesh_event_post(65u, &event, 6u);
    return 0;
}
