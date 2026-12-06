/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_init_ps_type;
extern uint32_t g_mesh_passive_scan_time;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t mesh_adjust_passive_scan_time(uint32_t beacon_interval)
{
    uint32_t scan_time = beacon_interval == 100u ? 300u :
                         beacon_interval == 1000u ? 1500u : 600u;
    int32_t threshold = g_mesh_init_ps_type == 0u ? 1000 : 300;

    if ((int32_t)beacon_interval > threshold)
        scan_time = 1500u;

    if (g_mesh_passive_scan_time != scan_time) {
        g_mesh_passive_scan_time = scan_time;

        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;

            if (osi != 0 && osi[83] != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                mesh_log_timestamp_fn timestamp_fn =
                    (mesh_log_timestamp_fn)osi[85];
                uint32_t timestamp = timestamp_fn();
                static const char tag[] = "mesh";

                log(3u, tag,
                    "I (%d) %s: [scan]new scanning time:%dms, beacon interval:%dms\n",
                    (int32_t)timestamp, tag,
                    (int32_t)g_mesh_passive_scan_time,
                    (int32_t)beacon_interval);
            }
        }
    }

    return 0u;
}
