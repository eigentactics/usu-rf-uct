/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_is_mesh_started;
extern uint8_t mesh_myself_mbox[12];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t mesh_recv(uint32_t, uint32_t, uint32_t, uint32_t,
                          uint32_t, uint32_t, uint32_t);

typedef uint32_t __attribute__((__may_alias__)) mesh_word_t;
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(uint32_t);

static const char mesh_log_strings[] =
    "mesh\0\0\0\0"
    "I (%d) %s: mesh is not started\n\0"
    "mesh.c\0\0"
    "I (%d) %s: %s %u null args\n";

static const char mesh_not_inited[] = "I (%d) %s: mesh is not inited\n";

static uint32_t mesh_recv_error(uint32_t error, unsigned line)
{
    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[332u / 4u];
            if (log != 0) {
                mesh_timestamp_fn timestamp =
                    (mesh_timestamp_fn)osi[340u / 4u];
                /* The RV32 call site leaves the error code in a0. */
                uint32_t stamp = timestamp(error);
                const char *tag = mesh_log_strings;

                if (error == 0x4008u) {
                    log(3u, tag, mesh_log_strings + 48, stamp, tag,
                        mesh_log_strings + 40, line);
                } else {
                    const char *format = error == 0x4002u
                        ? mesh_not_inited : mesh_log_strings + 8;
                    log(3u, tag, format, stamp, tag);
                }
            }
        }
    }
    return error;
}

uint32_t esp_mesh_recv(uint32_t from, uint32_t data, uint32_t timeout,
                       uint32_t flags, uint32_t options, uint32_t option_count)
{
    if (!g_is_mesh_inited)
        return mesh_recv_error(0x4002u, 0u);

    if (!g_is_mesh_started)
        return mesh_recv_error(0x4004u, 0u);

    if (*(const mesh_word_t *)(const void *)mesh_myself_mbox == 0u)
        return mesh_recv_error(0x4008u, 1465u);

    if (from == 0u)
        return mesh_recv_error(0x4008u, 1466u);

    if (data == 0u)
        return mesh_recv_error(0x4008u, 1467u);

    return mesh_recv(from, 0u, data, timeout, flags, options, option_count);
}
