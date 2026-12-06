/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_cfg_switch_parent[20];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t esp_mesh_get_switch_parent_paras(uint32_t arg)
{
    if (arg != 0) {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy((void *)(uintptr_t)arg, g_mesh_cfg_switch_parent,
             sizeof g_mesh_cfg_switch_parent);
        return 0;
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;

        if (osi != NULL) {
            mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];

            if (write_log != NULL) {
                static const char tag[] = "mesh";
                static const char file[] = "mesh.c";
                static const char format[] = "I (%d) %s: %s %u null args\n";
                mesh_log_timestamp_fn timestamp =
                    (mesh_log_timestamp_fn)osi[85];
                uint32_t now = timestamp();

                write_log(3u, tag, format, (int32_t)now, tag, file, 2579u);
            }
        }
    }

    return 0x4008u;
}
