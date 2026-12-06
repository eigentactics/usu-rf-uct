/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint16_t s_mesh_last_layer;
extern void **g_osi_funcs_p;

extern void *mesh_disconnect_memset(void *, int, size_t) __asm__("memset");
extern void esp_wifi_vnd_mesh_get(void *, uint32_t);
extern uint32_t esp_mesh_is_roots_found(void);
extern uint32_t mesh_nwk_change_layer(uint32_t, uint32_t);
extern void mesh_clear_parent(void)
    __asm__("esp_mesh_clear_parent.constprop.0.isra.0");
extern void esp_mesh_sta_connect(const char *, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef int32_t (*mesh_log_timestamp_fn)(void);

uint32_t mesh_root_process_disconnect(uint32_t event, uint32_t arg,
                                      uint32_t output_addr)
{
    _Alignas(4) uint8_t mesh_ie[58];

    mesh_disconnect_memset(mesh_ie, 0, sizeof mesh_ie);

    if (output_addr == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                if (log != NULL) {
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[340 / 4];
                    int32_t now = timestamp();
                    static const char tag[] = "mesh";
                    log(3, tag, "I (%d) %s: %s %u null args\n",
                        now, tag, "mesh_parent.c", 3122u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    if (*(const unsigned char *)&g_mesh_is_root == 0)
        return 0;

    esp_wifi_vnd_mesh_get(mesh_ie, 0);

    if (event == 5 &&
        ((mesh_ie[30] & 0x20u) != 0 || esp_mesh_is_roots_found() != 0)) {
        s_mesh_last_layer = (uint16_t)mesh_nwk_change_layer(5, arg);
        mesh_clear_parent();
        *(uint32_t *)(uintptr_t)output_addr = 6;
    } else {
        esp_mesh_sta_connect(__func__, 3138);
    }

    return 0;
}
