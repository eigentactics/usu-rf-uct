/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_get_subnet_nodes_num(uintptr_t, uintptr_t);
extern uint32_t mesh_set_io_process(void *);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(uint32_t);
typedef void (*mesh_osi_call_fn)(uintptr_t, uintptr_t);

static const char mesh_log_strings[] =
    "mesh\0\0\0\0"
    "I (%d) %s: mesh is not started\n\0"
    "mesh.c\0\0"
    "I (%d) %s: %s %u null args\n";

static void mesh_subnet_log_error(uint32_t error)
{
    if (g_log_level <= 2u)
        return;

    void **osi = g_osi_funcs_p;
    if (!osi)
        return;

    mesh_log_fn log_write = (mesh_log_fn)osi[83];
    if (!log_write)
        return;

    int timestamp = (int)((mesh_log_timestamp_fn)osi[85])(error);
    if (error == 0x4004u) {
        log_write(3u, mesh_log_strings, mesh_log_strings + 8,
                  timestamp, mesh_log_strings);
    } else {
        log_write(3u, mesh_log_strings, mesh_log_strings + 48,
                  timestamp, mesh_log_strings, mesh_log_strings + 40,
                  0xb72u);
    }
}

struct mesh_subnet_io_request {
    uint32_t operation;
    uintptr_t arg0;
    uintptr_t arg1;
};

static uint32_t mesh_subnet_nodes_num_impl(uintptr_t arg0, uintptr_t arg1)
    __asm__("mesh_subnet_nodes_num_impl")
    __attribute__((used, noinline));

static uint32_t mesh_subnet_nodes_num_impl(uintptr_t arg0, uintptr_t arg1)
{
    if (!g_is_mesh_started) {
        mesh_subnet_log_error(0x4004u);
        return 0x4004u;
    }

    if (!arg0) {
        mesh_subnet_log_error(0x4008u);
        return 0x4008u;
    }

    void *task = ((void *(*)(uintptr_t, uintptr_t))g_osi_funcs_p[41])(arg0, arg1);
    if (esp_mesh_is_nwk_running(task))
        return mesh_get_subnet_nodes_num(arg0, arg1);

    struct mesh_subnet_io_request request = { 2u, arg0, arg1 };
    return mesh_set_io_process(&request);
}

/* The binary consumes incoming a0 and a1 despite the void prototype.
   The tail jump passes both registers through without modifying them. */
__attribute__((naked))
uint32_t esp_mesh_get_subnet_nodes_num(void)
{
    __asm__("tail mesh_subnet_nodes_num_impl");
}
