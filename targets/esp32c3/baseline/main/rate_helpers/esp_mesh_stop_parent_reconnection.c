/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_stop_reconnection;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern void mesh_set_io_process(void *request);

uint32_t esp_mesh_stop_parent_reconnection(uint32_t stop)
{
    struct {
        uint32_t opcode;
        uint8_t payload[16];
    } request = {0};

    if (esp_mesh_is_nwk_inited() != 0) {
        typedef void *(*osi_callback_t)(void);
        osi_callback_t callback = (osi_callback_t)g_osi_funcs_p[41];

        void *task = callback();

        if (esp_mesh_is_nwk_running(task) == 0) {
            request.opcode = 7;
            request.payload[0] = (uint8_t)stop;
            mesh_set_io_process(&request);
            return 0;
        }
    }

    g_mesh_stop_reconnection = stop;
    return 0;
}
