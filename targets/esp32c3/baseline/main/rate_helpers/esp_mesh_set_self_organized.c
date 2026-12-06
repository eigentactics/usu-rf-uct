/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_set_self_organized(uint32_t, uint32_t, uint32_t);
extern uint32_t mesh_set_io_process(void *);

uint32_t esp_mesh_set_self_organized(uint32_t enable, uint32_t select_parent)
{
    uint32_t request[5] = {0};
    unsigned char *bytes = (unsigned char *)request;

    if (esp_mesh_is_nwk_inited() != 0) {
        void *(*callback)(void) = (void *(*)(void))g_osi_funcs_p[164 / 4];
        void *task = callback();

        if (esp_mesh_is_nwk_running(task) == 0) {
            bytes[4] = (unsigned char)enable;
            bytes[5] = (unsigned char)select_parent;
            return mesh_set_io_process(request);
        }
    }

    return mesh_set_self_organized(enable, select_parent, 2);
}
