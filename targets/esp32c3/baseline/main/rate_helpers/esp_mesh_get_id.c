/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

/* Use a separate C name so the six-byte copy remains an external call. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_get_id(uint32_t output)
{
    if (output != 0) {
        mesh_copy((void *)(uintptr_t)output, g_mesh_ext_cfg + 6, 6);
        return 0;
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
            if (write_log != NULL) {
                static const char tag[] = "mesh";
                mesh_log_timestamp_fn timestamp =
                    (mesh_log_timestamp_fn)osi[85];
                int time = (int)timestamp();

                write_log(3u, tag, "I (%d) %s: %s %u null args\n",
                          time, tag, "mesh.c", 1745u);
            }
        }
    }

    return UINT32_C(0x4008);
}
