/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

/* Use a non-builtin C name to retain the external memcpy call. */
extern void *mesh_config_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_get_config(uint32_t config)
{
    if (config != 0) {
        mesh_config_copy((void *)(uintptr_t)config, g_mesh_ext_cfg + 4, 184);
        return 0;
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
            if (log_write != NULL) {
                static const char tag[] = "mesh";
                mesh_log_timestamp_fn timestamp = (mesh_log_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                log_write(3, tag, "I (%d) %s: %s %u null args\n",
                          (int)now, tag, "mesh.c", 1666u);
            }
        }
    }

    return UINT32_C(0x4008);
}
