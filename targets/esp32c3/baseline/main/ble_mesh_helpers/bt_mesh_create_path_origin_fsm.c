/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct fsm_slist {
    void *head;
    void *tail;
};

typedef uint32_t (*sub_u32_fn)(void *);

extern void *fsm_mutex;
extern struct fsm_slist fsm_list;

extern void path_monitor_timeout(void);
extern void power_up_monitor_timeout(void);
extern void path_discovery_retry_timeout(void);
extern void path_use_timeout(void);

extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_subnet_get(uint32_t net_idx);
extern int bt_mesh_uar_valid(const void *uar);
extern void *find_path_origin_fsm(void *sub, uint32_t dst);
extern void path_origin_fsm_loop(void *fsm, uint32_t event);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern int bt_mesh_timer_alloc(void *timer, void (*cb)(void));
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

static uint8_t *fsm_action_init_part_0(void *sub, uint16_t dst)
{
    uint8_t *fsm = (uint8_t *)bt_mesh_ext_calloc(48);
    if (!fsm) {
        bt_mesh_lib_log_error("%s, Out of memory", "fsm_action_init");
        return (uint8_t *)0;
    }

    if (bt_mesh_timer_alloc(fsm + 32, path_monitor_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", "fsm_action_init");
        bt_mesh_ext_free(fsm);
        return (uint8_t *)0;
    }

    if (bt_mesh_timer_alloc(fsm + 36, power_up_monitor_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", "fsm_action_init");
        bt_mesh_timer_free(fsm + 32);
        bt_mesh_ext_free(fsm);
        return (uint8_t *)0;
    }

    if (bt_mesh_timer_alloc(fsm + 40, path_discovery_retry_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", "fsm_action_init");
        bt_mesh_timer_free(fsm + 36);
        bt_mesh_timer_free(fsm + 32);
        bt_mesh_ext_free(fsm);
        return (uint8_t *)0;
    }

    bt_mesh_lib_log_info("FsmInit:Dst:%04x", dst);
    bt_mesh_ext_timer_set_user_data(*(void **)(fsm + 32), fsm);
    bt_mesh_ext_timer_set_user_data(*(void **)(fsm + 36), fsm);
    bt_mesh_ext_timer_set_user_data(*(void **)(fsm + 40), fsm);

    uint32_t flags = *(const uint32_t *)bt_mesh_ext_config_get();
    if (!(flags & (1U << 22))) {
        if (bt_mesh_timer_alloc(fsm + 44, path_use_timeout)) {
            bt_mesh_lib_log_error("%s, Out of timer", "fsm_action_init");
            bt_mesh_timer_free(fsm + 40);
            bt_mesh_timer_free(fsm + 36);
            bt_mesh_timer_free(fsm + 32);
            bt_mesh_ext_free(fsm);
            return (uint8_t *)0;
        }
        bt_mesh_ext_timer_set_user_data(*(void **)(fsm + 44), fsm);
    }

    *(uint32_t *)(fsm + 8) = 11;
    *(void **)(fsm + 12) = sub;
    *(uint16_t *)(fsm + 30) = dst;
    fsm[24] = 0;

    bt_mesh_ext_r_mutex_lock(fsm_mutex);
    *(void **)fsm = (void *)0;
    if (!fsm_list.tail) {
        fsm_list.tail = fsm;
        fsm_list.head = fsm;
    } else {
        *(void **)fsm_list.tail = fsm;
        fsm_list.tail = fsm;
    }
    bt_mesh_ext_r_mutex_unlock(fsm_mutex);

    return fsm;
}

int bt_mesh_create_path_origin_fsm(void *sub, uint32_t dst, uint32_t has_dep, uint8_t *dep_uar)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint32_t df_state = ((sub_u32_fn)slot_fn(360))(sub);
    if (df_state != 1U) {
        bt_mesh_lib_log_error("Directed forwarding is not enabled!");
        return -22;
    }

    uint32_t flags = *(const uint32_t *)bt_mesh_ext_config_get();
    if (flags & (1U << 19)) {
        if (((sub_u32_fn)slot_fn(660))(sub) != 0xffffU) {
            sub_u32_fn fn360 = (sub_u32_fn)slot_fn(360);
            uint32_t net_idx = ((sub_u32_fn)slot_fn(660))(sub);
            void *s2 = bt_mesh_ext_subnet_get(net_idx);
            if (fn360(s2) != df_state) {
                bt_mesh_lib_log_error("Directed forwarding is not enabled!");
                return -22;
            }
        }
    }

    if (has_dep != 0) {
        if (!dep_uar || !bt_mesh_uar_valid(dep_uar)) {
            bt_mesh_lib_log_error("Invalid dependent origin to create path origin fsm");
            return -22;
        }
    }

    uint16_t d16 = (uint16_t)(dst - 1U);
    if (d16 > 0xfffcU || dst == 0xfffbU) {
        bt_mesh_lib_log_error("Invalid dst 0x%04x to create path origin fsm", dst);
        return -22;
    }

    if (find_path_origin_fsm(sub, dst)) {
        bt_mesh_lib_log_error("%s, Already in list", "fsm_action_init");
        bt_mesh_lib_log_error("Failed to create path origin fsm, dst 0x%04x", dst);
        return -5;
    }

    uint8_t *fsm = fsm_action_init_part_0(sub, (uint16_t)dst);
    if (!fsm) {
        bt_mesh_lib_log_error("Failed to create path origin fsm, dst 0x%04x", dst);
        return -5;
    }

    *(uint32_t *)(fsm + 4) = 0;
    if (has_dep != 0) {
        fsm[24] = 1;
        fsm[28] = dep_uar[2];
        fsm[26] = dep_uar[0];
        fsm[27] = dep_uar[1];
        fsm[29] = dep_uar[3];
    }

    path_origin_fsm_loop(fsm, 0);
    return 0;
}
