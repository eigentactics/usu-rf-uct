/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct fsm_slist {
    void *head;
    void *tail;
};

extern void *fsm_mutex;
extern struct fsm_slist fsm_list;

extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_r_mutex_create(void *mutex);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));

int bt_mesh_directed_forwarding_init(void)
{
    const uint8_t *cfg = bt_mesh_ext_config_get();
    fsm_mutex = bt_mesh_ext_calloc(cfg[43]);
    if (!fsm_mutex) {
        __assert_func("", 4885, "", "");
    }
    bt_mesh_ext_r_mutex_create(fsm_mutex);
    fsm_list.head = (void *)0;
    fsm_list.tail = (void *)0;
    bt_mesh_lib_log_info("Forwarding table init");
    return 0;
}
