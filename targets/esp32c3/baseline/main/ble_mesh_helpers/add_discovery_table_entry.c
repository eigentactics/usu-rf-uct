/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*sub_void_fn)(void *);
typedef void *(*sub_ptr_fn)(void *);

extern void path_discovery_timeout(void);
extern void lane_discovery_guard_timeout(void);
extern void path_reply_delay_timeout(void);
extern void path_request_delay_timeout(void);

extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern int bt_mesh_timer_alloc(void *timer, void (*cb)(void));
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

void *add_discovery_table_entry(uint8_t *param)
{
    void *sub = *(void **)(param + 0);
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return (void *)0;
    }

    uint8_t *entry = (uint8_t *)bt_mesh_ext_calloc(64);
    if (!entry) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return (void *)0;
    }

    if (bt_mesh_timer_alloc(entry + 44, path_discovery_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        bt_mesh_ext_free(entry);
        return (void *)0;
    }

    if (bt_mesh_timer_alloc(entry + 48, lane_discovery_guard_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        bt_mesh_timer_free(entry + 44);
        bt_mesh_ext_free(entry);
        return (void *)0;
    }

    if (bt_mesh_timer_alloc(entry + 52, path_reply_delay_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        bt_mesh_timer_free(entry + 48);
        bt_mesh_timer_free(entry + 44);
        bt_mesh_ext_free(entry);
        return (void *)0;
    }

    if (bt_mesh_timer_alloc(entry + 60, path_request_delay_timeout)) {
        bt_mesh_lib_log_error("%s, Out of timer", __func__);
        bt_mesh_timer_free(entry + 52);
        bt_mesh_timer_free(entry + 48);
        bt_mesh_timer_free(entry + 44);
        bt_mesh_ext_free(entry);
        return (void *)0;
    }

    bt_mesh_ext_timer_set_user_data(*(void **)(entry + 44), entry);
    bt_mesh_ext_timer_set_user_data(*(void **)(entry + 48), entry);
    bt_mesh_ext_timer_set_user_data(*(void **)(entry + 52), entry);
    bt_mesh_ext_timer_set_user_data(*(void **)(entry + 60), entry);

    *(uint32_t *)(entry + 4) = *(uint32_t *)(param + 0);
    *(uint16_t *)(entry + 16) = *(uint16_t *)(param + 4);
    entry[18] = param[6];
    uint8_t bw = param[7];
    entry[19] = bw;
    if (bw != 0) {
        *(uint16_t *)(entry + 20) = *(uint16_t *)(param + 8);
        entry[22] = param[10];
    } else {
        *(uint16_t *)(entry + 20) = 0;
        entry[22] = 0;
    }

    entry[23] = param[11];
    uint32_t f16 = *(uint32_t *)(param + 16);
    uint16_t target = *(uint16_t *)(param + 18);
    *(uint32_t *)(entry + 28) = *(uint32_t *)(param + 12);
    *(uint16_t *)(entry + 34) = target;
    entry[24] = (uint8_t)((entry[24] & 0xf0U) | ((f16 & 7U) << 1) | ((f16 >> 3) & 1U));
    entry[32] = param[17];
    *(uint16_t *)(entry + 40) = 0;
    *(uint32_t *)(entry + 36) = *(uint32_t *)(param + 20);

    ((sub_void_fn)slot_fn(492))(*(void **)param);
    bt_mesh_ext_r_mutex_lock(((sub_ptr_fn)slot_fn(500))(*(void **)param));

    uint8_t **list = (uint8_t **)((sub_ptr_fn)slot_fn(504))(*(void **)param);
    *(void **)entry = (void *)0;
    if (!list[1]) {
        list[1] = entry;
        list[0] = entry;
    } else {
        *(uint8_t **)list[1] = entry;
        list[1] = entry;
    }

    bt_mesh_ext_r_mutex_unlock(((sub_ptr_fn)slot_fn(500))(*(void **)param));
    bt_mesh_lib_log_info("DiscTbAdd:Fn:%d:Src:%04x:Dst:%04x", param[11], *(uint16_t *)(entry + 16), *(uint16_t *)(param + 18));
    return entry;
}
