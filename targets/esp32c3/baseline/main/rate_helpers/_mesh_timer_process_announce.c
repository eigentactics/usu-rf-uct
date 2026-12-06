/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint8_t esp_mesh_appie[64];

extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern uint32_t _mesh_check_roots_gone(void *, uint32_t, uint32_t);
extern void _mesh_roots_process_announce(uint32_t);
extern void wifi_mesh_event_post(uint32_t, const void *, size_t);

/* Keep these as external calls rather than compiler builtins. */
extern void *announce_copy(void *, const void *, size_t) __asm__("memcpy");
extern int announce_compare(const void *, const void *, size_t) __asm__("memcmp");

static uint32_t announce_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t _mesh_timer_process_announce(uint32_t arg)
{
    if ((wifi_vnd_ext_mesh_roots[0] & 1u) == 0 ||
        (wifi_vnd_ext_mesh_roots[8] & 1u) != 0)
        return UINT32_MAX;

    uint8_t mode = 0xa5;
    ieee80211_mesh_quick_get(
        (const void *)(uintptr_t)(announce_load_le32(esp_mesh_appie) + 2u),
        0, &mode);

    _Alignas(4) uint8_t local_mac[6] = {0};
    wifi_get_macaddr(1, local_mac);

    _Alignas(4) uint8_t ie_mac[6] = {0};
    ieee80211_mesh_quick_get(
        (const void *)(uintptr_t)(announce_load_le32(esp_mesh_appie) + 2u),
        15, ie_mac);

    unsigned count = wifi_vnd_ext_mesh_roots[1];
    uint32_t addr = announce_load_le32(wifi_vnd_ext_mesh_roots + 4);

    for (unsigned i = 0; i < count; ++i, addr += 12u) {
        void *entry = (void *)(uintptr_t)addr;
        if (mode == 1) {
            if (_mesh_check_roots_gone(entry, arg, 0) == 3 &&
                wifi_vnd_ext_mesh_roots[17] <= 4) {
                _Alignas(4) uint8_t event_data[12] = {0};
                announce_copy(event_data, entry, sizeof event_data);
                wifi_mesh_event_post(57, event_data, sizeof event_data);
            }
        } else {
            (void)_mesh_check_roots_gone(entry, arg, 0);
            const void *entry_mac = (const void *)(uintptr_t)(addr + 4u);
            if (announce_compare(ie_mac, entry_mac, sizeof ie_mac) == 0 ||
                announce_compare(local_mac, entry_mac, sizeof local_mac) == 0)
                _mesh_roots_process_announce(0);
        }
    }

    return 0;
}
