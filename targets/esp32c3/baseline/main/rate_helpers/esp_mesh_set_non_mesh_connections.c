/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void esp_wifi_set_non_mesh_connections(uint32_t);

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_set_non_mesh_connections(uint32_t count)
{
    if (count <= INT32_MAX) {
        const int mesh_count = g_mesh_ext_cfg[189];

        if ((int32_t)count <= 10 - mesh_count) {
            g_mesh_ext_cfg[188] = (uint8_t)count;
            g_mesh_ext_cfg[180] = (uint8_t)(mesh_count + count);
            esp_wifi_set_non_mesh_connections(count);
            return 0;
        }
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;

        if (osi != 0 && osi[83] != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
            static const char tag[] = "mesh";

            uint32_t now = timestamp();
            log(3, tag, "I (%d) %s: invalid non-mesh max_connection:%d\n",
                (int32_t)now, tag, (int32_t)count);
        }
    }

    return UINT32_C(0x4008);
}
