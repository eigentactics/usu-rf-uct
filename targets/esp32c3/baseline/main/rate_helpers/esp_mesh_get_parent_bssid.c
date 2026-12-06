/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t g_mesh_is_root;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_mesh_current_parent[92];

extern uint32_t esp_mesh_get_router_bssid(uint32_t);

/* Keep the external memcpy call rather than a compiler-generated copy. */
extern void *mesh_parent_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char mesh_log_strings[] =
    "mesh\0\0\0\0"
    "I (%d) %s: mesh is not started\n\0"
    "mesh.c\0\0"
    "I (%d) %s: %s %u null args\n";

uint32_t esp_mesh_get_parent_bssid(uint32_t addr)
{
    if (addr == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                if (log != NULL) {
                    uint32_t timestamp = ((mesh_timestamp_fn)osi[340 / 4])();
                    log(3u, mesh_log_strings, mesh_log_strings + 0x30,
                        timestamp, mesh_log_strings, mesh_log_strings + 0x28,
                        1883u);
                }
            }
        }
        return 0x4008u;
    }

    if (*(const unsigned char *)&g_mesh_is_root != 0) {
        (void)esp_mesh_get_router_bssid(addr);
    } else {
        (void)mesh_parent_memcpy((void *)(uintptr_t)addr,
                                 g_mesh_current_parent, 6);
    }

    return g_is_wifi_connected != 0 ? 0u : 0x400bu;
}
