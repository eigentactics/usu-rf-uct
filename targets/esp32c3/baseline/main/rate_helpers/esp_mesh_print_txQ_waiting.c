/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint8_t is_mesh_tx_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void mesh_print_txQ_waiting(void);

typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_print_txQ_waiting(void)
{
    static const char tag[] = "mesh";
    static const char format[] = "I (%d) %s: mesh is not started\n";

    if (g_is_mesh_started != 0) {
        if (is_mesh_tx_started != 0) {
            mesh_print_txQ_waiting();
            return 0;
        }
    } else if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[83];
            if (log_write != 0) {
                log_timestamp_fn log_timestamp = (log_timestamp_fn)osi[85];
                uint32_t timestamp = log_timestamp();
                log_write(3u, tag, format, (int32_t)timestamp, tag);
            }
        }
    }

    return UINT32_C(0x4004);
}
