/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_task[48];
extern uint8_t mesh_tx_mbox[168];
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef uint32_t (*mesh_queue_count_fn)(void *);
typedef int32_t (*mesh_queue_op_fn)(void *, void *, uint32_t);

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_schedule.c";
static const char null_args_fmt[] = "I (%d) %s: %s %u null args\n";
static const char flush_fmt[] =
    "I (%d) %s: <flush>upstream packets, connections(max):%d, waiting:%d, upQ:%d\n";
static const char push_failed_fmt[] =
    "W (%d) %s: [%s,%d] (flush upstream), push to mbox(xon task) failed, waiting:%d\n";

static inline void *flush_queue_handle(const uint8_t *slot)
{
    void *handle;
    __builtin_memcpy(&handle, slot, sizeof handle);
    return handle;
}

uint32_t esp_mesh_flush_upstream_packets(void)
{
    void *queue = flush_queue_handle(mesh_tx_task + 24);
    uint32_t level = g_log_level;
    unsigned null_args_line = 0;

    if (queue == 0)
        null_args_line = 0xE02;
    else if (flush_queue_handle(mesh_tx_mbox) == 0)
        null_args_line = 0xE03;

    if (null_args_line != 0) {
        if (level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0 && osi[83] != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                int32_t timestamp = (int32_t)((mesh_timestamp_fn)osi[85])();
                log(3, mesh_tag, null_args_fmt, timestamp, mesh_tag,
                    mesh_file, null_args_line);
            }
        }
        return UINT32_C(0x4008);
    }

    uint32_t message = 16;

    if (level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0 && osi[83] != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            int32_t timestamp = (int32_t)((mesh_timestamp_fn)osi[85])();
            int max_connections = g_mesh_ext_cfg[189];
            int32_t waiting = (int32_t)((mesh_queue_count_fn)g_osi_funcs_p[30])(
                flush_queue_handle(mesh_tx_task + 24));
            int32_t upstream = (int32_t)((mesh_queue_count_fn)g_osi_funcs_p[30])(
                flush_queue_handle(mesh_tx_mbox));
            log(3, mesh_tag, flush_fmt, timestamp, mesh_tag,
                max_connections, waiting, upstream);
        }
    }

    for (;;) {
        queue = flush_queue_handle(mesh_tx_task + 24);
        if (queue == 0)
            return 0;

        if (((mesh_queue_op_fn)g_osi_funcs_p[28])(queue, &message, 0) == 1)
            return 0;

        void **osi = g_osi_funcs_p;
        if (osi != 0 && osi[83] != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            int32_t timestamp = (int32_t)((mesh_timestamp_fn)osi[85])();
            int32_t waiting = (int32_t)((mesh_queue_count_fn)g_osi_funcs_p[30])(
                flush_queue_handle(mesh_tx_task + 24));
            log(2, mesh_tag, push_failed_fmt, timestamp, mesh_tag,
                mesh_file, 0xE0C, waiting);
        }

        ((mesh_queue_op_fn)g_osi_funcs_p[29])(
            flush_queue_handle(mesh_tx_task + 24), &message, 0);
        message = 16;
    }
}
