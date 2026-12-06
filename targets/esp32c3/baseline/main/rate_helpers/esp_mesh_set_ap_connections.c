/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_set_ap_connections(uint32_t connections)
{
    if (connections != 0 && connections <= INT32_MAX) {
        int reserved = g_mesh_ext_cfg[188];

        if ((int)connections <= 10 - reserved) {
            g_mesh_ext_cfg[189] = (uint8_t)connections;
            g_mesh_ext_cfg[180] = (uint8_t)(reserved + (int)connections);
            return 0;
        }
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;

        if (osi != 0 && osi[83] != 0) {
            static const char tag[] = "mesh";
            mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
            mesh_log_timestamp_fn log_timestamp =
                (mesh_log_timestamp_fn)osi[85];
            uint32_t timestamp = log_timestamp();

            log_write(3, tag,
                      "I (%d) %s: invalid mesh max_connection:%d\n",
                      (int)timestamp, tag, (int)connections);
        }
    }

    return UINT32_C(0x4008);
}
