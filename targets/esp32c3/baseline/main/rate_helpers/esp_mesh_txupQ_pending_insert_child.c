/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t mesh_conn_leave[712];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_txupQ_pending_insert_child(uint32_t child)
{
    if (child == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
                if (log_write != NULL) {
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[85];
                    static const char tag[] = "mesh";

                    uint32_t now = timestamp();
                    log_write(3, tag, "I (%d) %s: %s %u null args\n",
                              (int)now, tag, "mesh_schedule.c", 1457u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    for (unsigned i = 0; i < 10; ++i) {
        uint8_t *slot = mesh_conn_leave + i * 64u;
        if (slot[16] == 0) {
            void *(*volatile copy)(void *, const void *, size_t) = memcpy;
            copy(slot, (const void *)(uintptr_t)child, 64u);
            break;
        }
    }

    return 0;
}
