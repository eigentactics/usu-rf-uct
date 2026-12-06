/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t csa_bssid[6];

extern int esp_wifi_get_config(int interface, void *config);
extern int esp_wifi_set_config(int interface, void *config);
extern void esp_mesh_set_router_bssid(const uint8_t *bssid);

/* Use aliases so the compiler retains the external library calls. */
extern int mesh_lib_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *mesh_lib_memset(void *, int, size_t) __asm__("memset");
extern void *mesh_lib_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t mesh_csa_set_bssid(void)
{
    if (mesh_lib_memcmp(csa_bssid, MESH_ZERO_ADDR, sizeof csa_bssid) != 0) {
        _Alignas(8) uint8_t config[184];

        mesh_lib_memset(config, 0, sizeof config);
        if (esp_wifi_get_config(0, config) == 0) {
            config[100] = 1;
            mesh_lib_memcpy(config + 101, csa_bssid, sizeof csa_bssid);
            (void)esp_wifi_set_config(0, config);
            esp_mesh_set_router_bssid(csa_bssid);
        }

        __asm__ volatile (
            "sw zero, 0(%0)\n\t"
            "sh zero, 4(%0)"
            :
            : "r" (csa_bssid)
            : "memory"
        );
    }

    return 0;
}
