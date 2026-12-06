/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void esp_wifi_vnd_roots_set(uint32_t *);

typedef uint32_t (*mesh_log_timestamp_fn)(uint32_t);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t mesh_send_roots_gone(uint32_t arg)
{
    if (arg != 0) {
        uint32_t request[2] = {262u, arg};
        esp_wifi_vnd_roots_set(request);
        return 0;
    }

    const uint32_t invalid_arg = 0x4008u;

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
            if (write_log != 0) {
                static const char tag[] = "mesh";
                static const char format[] = "I (%d) %s: %s %u null args\n";
                static const char file[] = "mesh_parent.c";
                mesh_log_timestamp_fn timestamp =
                    (mesh_log_timestamp_fn)osi[85];
                uint32_t time = timestamp(invalid_arg);

                write_log(3u, tag, format, (int32_t)time, tag, file, 2869u);
            }
        }
    }

    return invalid_arg;
}
