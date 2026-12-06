/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern int bt_mesh_timer_alloc(void *timer, void *cb);
extern void bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void path_lifetime_timeout(void);
extern void path_echo_timeout(void);
extern void path_echo_reply_timeout(void);

int forwarding_table_entry_timer_init(void *entry)
{
    uint8_t *e = (uint8_t *)entry;
    if (!e) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -1;
    }

    if (bt_mesh_timer_alloc(e + 56, (void *)path_lifetime_timeout)) {
        bt_mesh_ext_free(e);
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        return -1;
    }

    if (bt_mesh_timer_alloc(e + 60, (void *)path_echo_timeout)) {
        bt_mesh_ext_timer_free(e + 56);
        bt_mesh_ext_free(e);
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        return -1;
    }

    if (bt_mesh_timer_alloc(e + 64, (void *)path_echo_reply_timeout)) {
        bt_mesh_ext_timer_free(e + 56);
        bt_mesh_ext_timer_free(e + 60);
        bt_mesh_ext_free(e);
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        return -1;
    }

    return 0;
}
