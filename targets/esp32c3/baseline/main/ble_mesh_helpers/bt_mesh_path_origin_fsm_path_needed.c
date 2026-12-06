/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_mesh_timer_remaining_get(void *timer);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void bt_mesh_path_origin_fsm_path_needed(uint8_t *fsm)
{
    if (!fsm) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return;
    }

    if (bt_mesh_timer_remaining_get(*(void **)(fsm + 32)) != 0 ||
        bt_mesh_timer_remaining_get(*(void **)(fsm + 36)) != 0 ||
        bt_mesh_timer_remaining_get(*(void **)(fsm + 40)) != 0) {
        bt_mesh_lib_log_info("Update event to Path Needed");
        *(uint32_t *)(fsm + 8) = 0;
    }
}
