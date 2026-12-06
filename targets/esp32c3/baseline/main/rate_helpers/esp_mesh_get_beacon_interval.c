/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t s_mesh_beacon_interval;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t esp_mesh_get_beacon_interval(void *out, void *unused,
                                      uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    if (out != 0) {
        *(uint32_t *)out = s_mesh_beacon_interval;
        return 0;
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[332u / 4u];
            if (log != 0) {
                static const char tag[] = "mesh";
                mesh_log_timestamp_fn timestamp =
                    (mesh_log_timestamp_fn)osi[340u / 4u];
                uint32_t now = timestamp();

                log(3u, tag, "I (%d) %s: %s %u null args\n",
                    (int32_t)now, tag, "mesh_parent.c", 0x21f6u);
            }
        }
    }

    return 0x4008u;
}
