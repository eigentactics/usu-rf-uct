/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_set_parent(const void *, const void *, uint32_t, uint32_t);
extern uint32_t mesh_set_io_process(void *);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_osi_slot41_fn)(uint32_t);

static uint32_t parent_error(uint32_t error)
{
    static const char tag[] = "mesh";
    static const char file[] = "mesh.c";
    void **osi;
    mesh_log_fn log;
    uint32_t timestamp;

    if (g_log_level <= 2u)
        return error;

    osi = g_osi_funcs_p;
    if (osi == NULL)
        return error;

    log = (mesh_log_fn)osi[83];
    if (log == NULL)
        return error;

    timestamp = ((mesh_timestamp_fn)osi[85])();
    switch (error) {
    case 0x4002u:
        log(3u, tag, "I (%d) %s: mesh is not inited\n",
            (int)timestamp, tag);
        break;
    case 0x4003u:
        log(3u, tag, "I (%d) %s: mesh is not configured\n",
            (int)timestamp, tag);
        break;
    case 0x4008u:
        log(3u, tag, "I (%d) %s: %s %u null args\n",
            (int)timestamp, tag, file, 0x920u);
        break;
    }

    return error;
}

/* The disassembly consumes a0–a3 on entry, so the ABI takes four arguments
 * despite the supplied (void) prototype. */
uint32_t esp_mesh_set_parent(const void *parent, const void *mesh_id,
                             uint32_t type, uint32_t layer)
{
    uint32_t initialized;

    if (g_is_mesh_inited == 0)
        return parent_error(0x4002u);
    if (g_mesh_ext_cfg[0] == 0)
        return parent_error(0x4003u);
    if (parent == NULL)
        return parent_error(0x4008u);

    initialized = esp_mesh_is_nwk_inited();
    if (initialized != 0) {
        void *task = ((void *(*)(uint32_t))g_osi_funcs_p[41])(initialized);
        if (esp_mesh_is_nwk_running(task) == 0) {
            uint32_t request[5] = {
                4u,
                (uint32_t)(uintptr_t)parent,
                (uint32_t)(uintptr_t)mesh_id,
                type,
                layer
            };
            return mesh_set_io_process(request);
        }
    }

    return mesh_set_parent(parent, mesh_id, type, layer);
}
