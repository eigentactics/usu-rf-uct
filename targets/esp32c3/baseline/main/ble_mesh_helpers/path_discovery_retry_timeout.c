/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void path_origin_fsm_loop(void *fsm, int event);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));

void path_discovery_retry_timeout(void *timer)
{
    uint8_t *fsm = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!fsm) {
        __assert_func("", 577, "", "");
    }

    int ev = (*(uint32_t *)(fsm + 8) != 0) ? 1 : 0;
    bt_mesh_lib_log_info("PathDiscReTmOut:UpdFsm:%p:Evt:%d", (void *)fsm, ev);
    *(uint32_t *)(fsm + 8) = 11;
    path_origin_fsm_loop(fsm, ev);
}
