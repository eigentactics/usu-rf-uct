/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void remove_forwarding_table_entry(void *entry);
extern void *bt_mesh_ext_funcs_get(void);
extern void path_origin_fsm_loop(void *fsm, int event);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));

void path_echo_reply_timeout(void *timer)
{
    bt_mesh_lib_log_warn("Path Echo Reply Timeout timer expired");
    uint8_t *fwd = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!fwd) {
        __assert_func("", 1785, "", "");
    }

    remove_forwarding_table_entry(fwd);
    void *sub = *(void **)(fwd + 4);
    if (sub) {
        void **funcs = (void **)bt_mesh_ext_funcs_get();
        void (*fn)(void *) = (void (*)(void *))funcs[532 / 4];
        fn(sub);
    } else {
        bt_mesh_lib_log_warn("Update FDT update_id failed");
    }

    path_origin_fsm_loop(*(void **)(fwd + 12), 7);
}
