/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);
extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_lane_disc_guard_interval_get(void);
extern void bt_mesh_timer_submit(void *timer, uint32_t timeout);
extern void path_origin_fsm_loop(void *fsm, int event);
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

void path_discovery_timeout(void *timer)
{
    bt_mesh_lib_log_info("Path Discovery timer expired");
    uint8_t *disc = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!disc) {
        __assert_func("", 1444, "", "");
    }

    uint16_t orig = *(uint16_t *)(disc + 16);
    if (orig != bt_mesh_ext_primary_addr()) {
        if (*(void **)(disc + 4)) {
            remove_discovery_table_entry_part_0(disc);
        } else {
            bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
        }
        return;
    }

    void *fsm = *(void **)(disc + 8);
    if (!fsm) {
        if (*(void **)(disc + 4)) {
            remove_discovery_table_entry_part_0(disc);
        } else {
            bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
        }
        bt_mesh_lib_log_error("Path discovery timeout, no Path Origin fsm exists");
        return;
    }

    uint8_t *fwd = *(uint8_t **)(disc + 12);
    if (!fwd) {
        bt_mesh_lib_log_warn("Path discovery timeout, no forward table entry found");
        if (*(void **)(disc + 4)) {
            remove_discovery_table_entry_part_0(disc);
        } else {
            bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
        }
        path_origin_fsm_loop(fsm, 4);
        return;
    }

    if (fwd[16] & 4) {
        fwd[16] &= (uint8_t)~4;
    }

    uint8_t b49 = fwd[49];
    uint8_t b50 = fwd[50];
    if (b49 < b50) {
        void **funcs = (void **)bt_mesh_ext_funcs_get();
        uint32_t (*fn)(void *) = (uint32_t (*)(void *))funcs[544 / 4];
        uint32_t res = fn(*(void **)(*(uint8_t **)(disc + 12) + 4));
        if (b50 < res) {
            uint32_t ms = (bt_mesh_lane_disc_guard_interval_get() & 1) ? 10000 : 2000;
            bt_mesh_lib_log_info("Start Lane Discovery Guard timer, %ldms", ms);
            bt_mesh_timer_submit(*(void **)(disc + 48), ms);
            return;
        }
        fwd = *(uint8_t **)(disc + 12);
    }

    if (*(void **)(disc + 4)) {
        remove_discovery_table_entry_part_0(disc);
    } else {
        bt_mesh_lib_log_error("%s, Invalid parameter", "remove_discovery_table_entry");
    }

    uint8_t wanted = fwd[50];
    if (wanted != 0) {
        void **funcs = (void **)bt_mesh_ext_funcs_get();
        uint32_t (*fn)(void *) = (uint32_t (*)(void *))funcs[544 / 4];
        uint32_t res = fn(*(void **)(fwd + 4));
        if (res >= wanted) {
            path_origin_fsm_loop(fsm, 3);
            return;
        }
    }

    path_origin_fsm_loop(fsm, 4);
}
