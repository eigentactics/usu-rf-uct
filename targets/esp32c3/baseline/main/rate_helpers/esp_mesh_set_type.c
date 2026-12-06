/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_set_type(uint32_t type);
extern uint32_t mesh_set_io_process(void *request);

typedef void (*mesh_log_fn)(unsigned level, const char *tag,
                            const char *format, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void *(*mesh_current_task_fn)(void);

/* The pinned RV32 implementation takes the mesh type in a0. */
uint32_t esp_mesh_set_type(uint32_t type)
{
    if (g_is_mesh_inited == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;

            if (osi != 0 && osi[83] != 0) {
                static const char tag[] = "mesh";
                static const char format[] =
                    "I (%d) %s: mesh is not inited\n";
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();

                log(3u, tag, format, timestamp, tag);
            }
        }
        return UINT32_C(0x4002);
    }

    uint32_t request[5] = {0};

    if (esp_mesh_is_nwk_inited() != 0) {
        void *task = ((mesh_current_task_fn)g_osi_funcs_p[41])();

        if (esp_mesh_is_nwk_running(task) == 0) {
            request[0] = 8u;
            request[1] = type;
            return mesh_set_io_process(request);
        }
    }

    return mesh_set_type(type);
}
