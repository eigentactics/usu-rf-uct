/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void esp_mesh_get_router_bssid(uint8_t *);
extern int is_zero_addr(const uint8_t *);
extern int router_bssid_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

uint32_t esp_mesh_is_same_router(void *router, void *unused_ptr,
                                 uint32_t unused_a, uint32_t unused_b)
{
    _Alignas(4) uint8_t bssid[6] = {0};

    (void)unused_ptr;
    (void)unused_a;
    (void)unused_b;

    esp_mesh_get_router_bssid(bssid);
    if (is_zero_addr(bssid) != 0)
        return 0;

    if (router == NULL)
        return UINT32_MAX;

    return router_bssid_memcmp(bssid, (const uint8_t *)router + 7,
                               sizeof bssid) == 0;
}
