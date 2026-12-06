/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_get_subnet_nodes_list(const void *, void *, int);

struct subnet_nodes_request {
    uint32_t operation;
    const void *subnet;
    int node_count;
    void *nodes;
};

extern uint32_t mesh_set_io_process(struct subnet_nodes_request *);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef unsigned (*mesh_log_timestamp_fn)(void);
typedef void *(*mesh_current_task_fn)(void);

/* The machine-code entry point uses a0, a1, and a2 as arguments,
   despite the supplied void prototype. */
uint32_t esp_mesh_get_subnet_nodes_list(const void *subnet, void *nodes,
                                       int node_count)
{
    static const char tag[] = "mesh";
    static const char file[] = "mesh.c";
    static const char not_started[] = "I (%d) %s: mesh is not started\n";
    static const char null_args[] = "I (%d) %s: %s %u null args\n";

    if (!g_is_mesh_started) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != 0) {
                    unsigned timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    log(3u, tag, not_started, timestamp, tag);
                }
            }
        }
        return 0x4004u;
    }

    if (subnet == 0 || nodes == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != 0) {
                    unsigned timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    log(3u, tag, null_args, timestamp, tag, file,
                        subnet == 0 ? 0xb88u : 0xb89u);
                }
            }
        }
        return 0x4008u;
    }

    if (node_count == 0)
        return 0x4008u;

    void *task = ((mesh_current_task_fn)g_osi_funcs_p[41])();

    if (esp_mesh_is_nwk_running(task) != 0u)
        return mesh_get_subnet_nodes_list(subnet, nodes, node_count);

    struct subnet_nodes_request request = {3u, subnet, node_count, nodes};
    return mesh_set_io_process(&request);
}
