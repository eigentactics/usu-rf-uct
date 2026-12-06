/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct fsm_slist {
    void *head;
    void *tail;
};

typedef uint32_t (*model_u32_fn)(void *);

extern void *fsm_mutex;
extern struct fsm_slist fsm_list;

extern void path_monitor_timeout(void);
extern void power_up_monitor_timeout(void);
extern void path_discovery_retry_timeout(void);
extern void path_use_timeout(void);

extern void *bt_mesh_ext_model_get_pub(void *model);
extern void *bt_mesh_ext_model_get_pub_msg(void *model);
extern uint32_t bt_mesh_ext_model_get_pub_addr(void *model);
extern uint32_t bt_mesh_ext_model_get_pub_key(void *model);
extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_app_key_get(uint32_t app_idx);
extern uint32_t bt_mesh_ext_app_key_get_net_idx(void *app_key);
extern void *bt_mesh_ext_subnet_get(uint32_t net_idx);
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
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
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

static __attribute__((noinline)) int log_app_key_err(uint32_t pub_key)
{
    bt_mesh_lib_log_error("AppKey 0x%03x not found", pub_key);
    return -125;
}

int bt_mesh_power_up_create_path_origin_fsm(void *model)
{
    if (!model) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (!bt_mesh_ext_model_get_pub(model) || !bt_mesh_ext_model_get_pub_msg(model)) {
        bt_mesh_lib_log_error("Model has no publication support");
        return -5;
    }

    uint32_t pub_addr = bt_mesh_ext_model_get_pub_addr(model);
    uint32_t pub_key = bt_mesh_ext_model_get_pub_key(model);
    if (!pub_addr) {
        bt_mesh_lib_log_warn("Unassigned publish address");
        return -5;
    }

    if (!((model_u32_fn)slot_fn(340))(model)) {
        bt_mesh_lib_log_warn("Managed flooding policy");
        return -134;
    }

    void *app_key = bt_mesh_ext_app_key_get(pub_key);
    if (!app_key) {
        return log_app_key_err(pub_key);
    }

    void *sub = bt_mesh_ext_subnet_get(bt_mesh_ext_app_key_get_net_idx(app_key));
    if (!sub) {
        bt_mesh_lib_log_error("Subnet 0x%04x not found", bt_mesh_ext_app_key_get_net_idx(app_key));
        return -125;
    }

    if (find_path_origin_fsm(sub, bt_mesh_ext_model_get_pub_addr(model))) {
        bt_mesh_lib_log_warn("Path origin fsm already exists, dst 0x%04x", pub_addr);
        return 0;
    }

    if (find_path_origin_fsm(sub, pub_addr)) {
        bt_mesh_lib_log_error("%s, Already in list", "fsm_action_init");
        bt_mesh_lib_log_error("Failed to create path origin fsm, dst 0x%04x", pub_addr);
        return -5;
    }

    uint8_t *fsm = fsm_action_init_part_0(sub, (uint16_t)pub_addr);
    if (!fsm) {
        bt_mesh_lib_log_error("Failed to create path origin fsm, dst 0x%04x", pub_addr);
        return -5;
    }

    *(uint32_t *)(fsm + 4) = 1;
    path_origin_fsm_loop(fsm, 2);
    return 0;
}
