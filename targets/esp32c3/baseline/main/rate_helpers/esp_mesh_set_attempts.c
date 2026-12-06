/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

_Alignas(4) extern uint8_t g_mesh_cfg_attemps[16];
extern uint32_t g_mesh_monitor_parent_beacon_count;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_set_attempts(uint32_t address)
{
    const uint32_t invalid_argument = UINT32_C(0x4008);

    if (address == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
                if (log_write != NULL) {
                    static const char tag[] = "mesh";
                    mesh_log_timestamp_fn timestamp =
                        (mesh_log_timestamp_fn)osi[85];
                    uint32_t now = timestamp();
                    log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                              now, tag, "mesh.c", 0x9bd);
                }
            }
        }
        return invalid_argument;
    }

    const uint32_t *input = (const uint32_t *)(uintptr_t)address;
    uint32_t attempts[4];

    for (unsigned i = 0; i < 4; ++i) {
        memcpy(&attempts[i], input + i, sizeof attempts[i]);
        if ((attempts[i] & UINT32_C(0x80000000)) != 0)
            return invalid_argument;
    }

    for (unsigned i = 0; i < 4; ++i) {
        if (attempts[i] != 0)
            memcpy(g_mesh_cfg_attemps + i * sizeof attempts[i],
                   &attempts[i], sizeof attempts[i]);
    }

    if (attempts[3] != 0)
        g_mesh_monitor_parent_beacon_count = 10;

    return 0;
}
