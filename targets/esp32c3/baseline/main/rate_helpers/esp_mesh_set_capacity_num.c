/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_is_mesh_started;
extern uint32_t g_mesh_rt_capacity;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

/* The RV32 implementation takes the capacity in a0, despite the listed
 * (void) prototype. A no-argument C definition cannot preserve that input.
 */
uint32_t esp_mesh_set_capacity_num(uint32_t capacity)
{
    if (g_is_mesh_inited == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
                if (write_log != 0) {
                    static const char tag[] = "mesh";
                    static const char format[] =
                        "I (%d) %s: mesh is not inited\n";
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[85];
                    uint32_t now = timestamp();
                    write_log(3u, tag, format, (int)now, tag);
                }
            }
        }
        return 0x4002u;
    }

    if (g_is_mesh_started != 0)
        return 0x4006u;

    if (capacity - 1u > 999u)
        return 0x4008u;

    g_mesh_rt_capacity = capacity;
    return 0u;
}
