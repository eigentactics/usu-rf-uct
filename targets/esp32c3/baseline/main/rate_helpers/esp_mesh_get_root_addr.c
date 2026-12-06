/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ie[58];
extern uint8_t MESH_ZERO_ADDR[6];

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

uint32_t esp_mesh_get_root_addr(uint32_t addr)
{
    if (addr == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;

            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];

                if (log != NULL) {
                    mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
                    static const char tag[] = "mesh";
                    int32_t now = (int32_t)timestamp();

                    log(3u, tag, "I (%d) %s: %s %u null args\n",
                        now, tag, "mesh.c", 2482u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    const uint8_t *root_addr = g_mesh_ie + 31;

    /* Keep the external calls even when the compiler recognizes these routines. */
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;
    if (compare(root_addr, MESH_ZERO_ADDR, 6) == 0 ||
        g_mesh_ie[37] == 0x88u) {
        return UINT32_MAX;
    }

    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy((void *)(uintptr_t)addr, root_addr, 6);
    return 0;
}
