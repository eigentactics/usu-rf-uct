/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_mbox[168];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void mesh_xon_flush_packets(void);

typedef void *mesh_queue_handle_t __attribute__((__may_alias__));
typedef uint32_t (*mesh_queue_count_fn)(void *);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char mesh_log_tag[] = "mesh";
static const char mesh_flush_format[] =
    "I (%d) %s: <flush>upstream packets, waitingQ:%d\n";

static uint32_t mesh_upstream_queue_count(void **osi)
{
    mesh_queue_count_fn count = (mesh_queue_count_fn)osi[120 / 4];
    void *queue = *(const mesh_queue_handle_t *)(const void *)mesh_tx_mbox;
    return count(queue);
}

uint32_t mesh_flush_upstream_packets(void)
{
    if (mesh_upstream_queue_count(g_osi_funcs_p) == 0)
        return 0;

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
            if (log != 0) {
                mesh_timestamp_fn timestamp =
                    (mesh_timestamp_fn)osi[340 / 4];
                uint32_t now = timestamp();
                uint32_t waiting = mesh_upstream_queue_count(g_osi_funcs_p);
                log(3u, mesh_log_tag, mesh_flush_format,
                    (int32_t)now, mesh_log_tag, (int32_t)waiting);
            }
        }
    }

    mesh_xon_flush_packets();
    return 0;
}
