/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t esp_mesh_get_router(uint32_t output)
{
    if (output != 0) {
        memcpy((void *)(uintptr_t)output, g_mesh_ext_cfg + 12, 104);
        return 0;
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;

        if (osi != NULL) {
            mesh_log_write_fn log_write = (mesh_log_write_fn)osi[332 / 4];

            if (log_write != NULL) {
                static const char tag[] = "mesh";
                static const char file[] = "mesh.c";
                static const char format[] =
                    "I (%d) %s: %s %u null args\n";
                mesh_log_timestamp_fn timestamp =
                    (mesh_log_timestamp_fn)osi[340 / 4];
                uint32_t ticks = timestamp();

                log_write(3u, tag, format, (int32_t)ticks, tag, file, 1690u);
            }
        }
    }

    return 0x4008u;
}
