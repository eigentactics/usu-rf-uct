/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int32_t esp_mesh_get_router_bssid(uint8_t *);
extern int32_t esp_mesh_set_router_bssid(const uint8_t *);
extern int32_t wifi_mesh_event_post(uint32_t, const void *, size_t);

/* Use aliases so the compiler preserves the two external library calls. */
extern int assoc_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *assoc_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

uint32_t esp_mesh_parse_ext_assoc_ie(uint32_t first, uint32_t ie_addr)
{
    if (first == 0 || ie_addr == 0)
        return UINT32_MAX;

    const uint8_t *bssid = (const uint8_t *)(uintptr_t)(ie_addr + 7u);
    _Alignas(4) uint8_t current_bssid[6] = {0};
    _Alignas(4) uint8_t event_bssid[6];

    (void)esp_mesh_get_router_bssid(current_bssid);
    if (assoc_memcmp(current_bssid, bssid, sizeof current_bssid) == 0)
        return 0;

    (void)esp_mesh_set_router_bssid(bssid);
    (void)assoc_memcpy(event_bssid, bssid, sizeof event_bssid);
    (void)wifi_mesh_event_post(67u, event_bssid, sizeof event_bssid);
    return 0;
}
