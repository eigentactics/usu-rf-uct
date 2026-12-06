/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_cfg_attemps[16];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t esp_mesh_get_attempts(uint32_t out)
{
    if (out != 0) {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy((void *)(uintptr_t)out, g_mesh_cfg_attemps, 16);
        return 0;
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != NULL) {
                static const char tag[] = "mesh";
                mesh_log_timestamp_fn timestamp = (mesh_log_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                log(3, tag, "I (%d) %s: %s %u null args\n",
                    (int)now, tag, "mesh.c", 0x9d5u);
            }
        }
    }

    return 0x4008u;
}
