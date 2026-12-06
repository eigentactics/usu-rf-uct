/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_xmit_state_mbox[12];

typedef int32_t (*mesh_queue_send_fn)(void *, const void *, uint32_t);
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_push_to_xmit_state_queue(uint32_t item)
{
    unsigned line = 0x9dd;

    if (item != 0) {
        uint32_t handle;
        __builtin_memcpy(&handle, mesh_xmit_state_mbox, sizeof handle);

        if (handle != 0) {
            mesh_queue_send_fn send = (mesh_queue_send_fn)g_osi_funcs_p[27];
            return send((void *)(uintptr_t)handle,
                        (const void *)(uintptr_t)item, 0) == 1
                       ? 0u : 0x400cu;
        }

        line = 0x9de;
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
            if (log_write != 0) {
                static const char tag[] = "mesh";
                mesh_log_timestamp_fn timestamp =
                    (mesh_log_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                          now, tag, "mesh.c", line);
            }
        }
    }

    return 0x4008u;
}
