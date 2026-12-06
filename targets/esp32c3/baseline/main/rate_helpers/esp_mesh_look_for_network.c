/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint32_t esp_mesh_is_nwk_inited(void);
extern uint32_t esp_mesh_is_nwk_running(void *);
extern uint32_t mesh_look_for_network(void);
extern uint32_t mesh_set_io_process(void *process);

uint32_t esp_mesh_look_for_network(void)
{
    uint32_t process[5] = {0};
    uint32_t inited = esp_mesh_is_nwk_inited();

    if (inited != 0) {
        /* On RV32, slot 41 is at byte offset 164. The call retains a0. */
        void *task = ((void *(*)(uint32_t))g_osi_funcs_p[41])(inited);

        if (esp_mesh_is_nwk_running(task) == 0) {
            process[0] = 11;
            return mesh_set_io_process(process);
        }
    }

    return mesh_look_for_network();
}
