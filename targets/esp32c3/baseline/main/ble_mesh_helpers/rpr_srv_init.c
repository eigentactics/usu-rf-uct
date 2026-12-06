/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t *rpr_srv;
extern uint8_t rpr_srv_match_info[18];
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_mutex_create(void *mutex);
extern int bt_mesh_timer_alloc(void *timer_ptr, void (*cb)(void *));
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern void reset_rpr_scan_state(void *srv);
extern void bt_mesh_ext_model_set_key(void *model, uint16_t net_idx, uint16_t app_idx);
extern void bt_mesh_ext_model_set_user_data(void *model, void *data);
extern void rpr_scan_timeout(void *work);
extern void rpr_link_open_timeout(void *work);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_warn(const char *fmt, ...);

int rpr_srv_init(void *model)
{
    if (!model) {
        bt_mesh_lib_log_error("Invalid Remote Provisioning Server model");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model)) {
        bt_mesh_lib_log_warn("%s, Already", __func__);
        return -120;
    }

    uint8_t *srv = (uint8_t *)bt_mesh_ext_calloc(128);
    if (!srv) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    uint16_t max_scan = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32);
    *(void **)(srv + 48) = bt_mesh_ext_calloc((uint32_t)max_scan * 24U);
    if (!*(void **)(srv + 48)) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(srv);
        return -12;
    }

    uint16_t max_ext = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 34);
    *(void **)(srv + 52) = bt_mesh_ext_calloc((uint32_t)max_ext * 172U);
    if (!*(void **)(srv + 52)) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(*(void **)(srv + 48));
        bt_mesh_ext_free(srv);
        return -12;
    }

    uint8_t mutex_sz = *((const uint8_t *)bt_mesh_ext_config_get() + 43);
    *(void **)(srv + 4) = bt_mesh_ext_calloc(mutex_sz);
    if (!*(void **)(srv + 4)) {
        __assert_func("", 2021, "", "");
    }
    bt_mesh_ext_mutex_create(*(void **)(srv + 4));

    mutex_sz = *((const uint8_t *)bt_mesh_ext_config_get() + 43);
    *(void **)(srv + 8) = bt_mesh_ext_calloc(mutex_sz);
    if (!*(void **)(srv + 8)) {
        __assert_func("", 2025, "", "");
    }
    bt_mesh_ext_mutex_create(*(void **)(srv + 8));

    mutex_sz = *((const uint8_t *)bt_mesh_ext_config_get() + 43);
    *(void **)(srv + 124) = bt_mesh_ext_calloc(mutex_sz);
    if (!*(void **)(srv + 124)) {
        __assert_func("", 2029, "", "");
    }
    bt_mesh_ext_mutex_create(*(void **)(srv + 124));

    srv[12] = (uint8_t)*(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32);
    srv[13] = (uint8_t)((*(const uint32_t *)((const uint8_t *)bt_mesh_ext_config_get() + 4) >> 6) & 1U);

    if ((*(const uint32_t *)bt_mesh_ext_config_get()) & 2U) {
        typedef void (*fn280_t)(int, int, int);
        (*(fn280_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 280))(0, 6, 0);
    }

    if (bt_mesh_timer_alloc(srv + 24, rpr_scan_timeout) != 0) {
        return -5;
    }
    bt_mesh_ext_timer_set_user_data(*(void **)(srv + 24), srv);
    reset_rpr_scan_state(srv);

    srv[64] = 0;
    memset(srv + 65, 0, 16);
    srv[94] = 3;
    srv[81] = 0;
    srv[82] = 0;
    srv[90] = 0;
    srv[91] = 0;
    srv[92] = 0;
    srv[93] = 0;

    if (bt_mesh_timer_alloc(srv + 120, rpr_link_open_timeout) != 0) {
        return -5;
    }
    bt_mesh_ext_timer_set_user_data(*(void **)(srv + 120), srv);

    *(uint32_t *)(srv + 112) = 0;
    *(uint32_t *)(srv + 116) = 0;
    bt_mesh_ext_model_set_key(model, 0, 0xfffe);
    *(void **)srv = model;
    bt_mesh_ext_model_set_user_data(model, srv);

    volatile uint32_t *p32 = (volatile uint32_t *)rpr_srv_match_info;
    p32[0] = 0;
    p32[1] = 0;
    p32[2] = 0;
    p32[3] = 0;
    *(volatile uint16_t *)&p32[4] = 0;

    rpr_srv = srv;
    return 0;
}
