/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void remove_forwarding_table_entry(void *entry);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));

void path_lifetime_timeout(void *timer)
{
    void *fwd = bt_mesh_ext_timer_get_user_data(timer);
    if (!fwd) {
        __assert_func("", 1749, "", "");
    }

    bt_mesh_lib_log_warn("Path Lifetime timer expired, origin 0x%04x, target 0x%04x",
                         *(uint16_t *)((uint8_t *)fwd + 24), *(uint16_t *)((uint8_t *)fwd + 36));
    remove_forwarding_table_entry(fwd);
}
