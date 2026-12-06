/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern int send_path_request(void *disc);
extern void *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_r_mutex_lock(void *mutex);
extern int bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_free(void *ptr);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));

static void remove_discovery_table_entry_part_0(uint8_t *disc)
{
    bt_mesh_lib_log_info("RmDisc:Src:%04x:Dst:%04x", *(uint16_t *)(disc + 16), *(uint16_t *)(disc + 34));
    void **funcs = (void **)bt_mesh_ext_funcs_get();
    void *(*get_mutex)(void *) = (void *(*)(void *))funcs[500 / 4];
    bt_mesh_ext_r_mutex_lock(get_mutex(*(void **)(disc + 4)));

    funcs = (void **)bt_mesh_ext_funcs_get();
    void **(*get_list)(void *) = (void **(*)(void *))funcs[504 / 4];
    void **list = get_list(*(void **)(disc + 4));
    void *head = list[0];
    if (head != NULL) {
        void *prev = NULL;
        void *cur = head;
        while (cur != disc) {
            prev = cur;
            cur = *(void **)cur;
            if (!cur) {
                break;
            }
        }
        if (cur == disc) {
            void *next = *(void **)disc;
            void *tail = list[1];
            if (prev == NULL) {
                list[0] = next;
            } else {
                *(void **)prev = next;
            }
            if (disc == tail) {
                list[1] = prev;
            }
            *(void **)disc = NULL;
        }
    }

    funcs = (void **)bt_mesh_ext_funcs_get();
    get_mutex = (void *(*)(void *))funcs[500 / 4];
    bt_mesh_ext_r_mutex_unlock(get_mutex(*(void **)(disc + 4)));
    bt_mesh_timer_free(disc + 44);
    bt_mesh_timer_free(disc + 48);
    bt_mesh_timer_free(disc + 52);
    bt_mesh_timer_free(disc + 60);

    uint8_t *fsm = *(uint8_t **)(disc + 8);
    if (fsm) {
        *(uint32_t *)(fsm + 16) = 0;
        bt_mesh_lib_log_debug("ClrFsmDisc:%p", (void *)fsm);
    }
    uint8_t *fwd = *(uint8_t **)(disc + 12);
    if (fwd) {
        *(uint32_t *)(fwd + 8) = 0;
        bt_mesh_lib_log_debug("ClrFwDisc:%p", (void *)fwd);
    }

    funcs = (void **)bt_mesh_ext_funcs_get();
    void (*sub_cb)(void *) = (void (*)(void *))funcs[496 / 4];
    sub_cb(*(void **)(disc + 4));
    bt_mesh_ext_free(disc);
}

void lane_discovery_guard_timeout(void *timer)
{
    bt_mesh_lib_log_info("Lane Discovery Guard timer expired");
    uint8_t *disc = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!disc) {
        __assert_func("", 1535, "", "");
    }

    disc[40] = 0;
    if (send_path_request(disc)) {
        bt_mesh_lib_log_error("Lane discovery, failed to send Path Request");
        if (*(void **)(disc + 4)) {
            remove_discovery_table_entry_part_0(disc);
        } else {
            bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
        }
    }
}
