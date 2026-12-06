/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_model_set_user_data_model(void *model, void *val);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(void *model, size_t size);
extern void bt_mesh_ext_model_set_user_data_op_pair(void *model, const void *op_pair);
extern void bt_mesh_ext_model_set_user_data_internal_data(void *model, void *data);
extern void *bt_mesh_ext_model_get_user_data_internal_data_queue(void *model);
extern void bt_mesh_ext_model_set_user_data_vendor_data(void *model, void *data);
extern void bt_mesh_ext_mutex_create(void *lock);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
__attribute__((noreturn)) extern void __assert_func(const char *file, int line, const char *func, const char *expr);

extern const uint8_t mbt_op_pair[];
extern void *mbt_cli_lock;

int mbt_cli_init(void *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid BLOB Transfer Client model");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client context provided");
        return -22;
    }

    void *internal_data = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[41]);
    if (internal_data == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_set_user_data_model(model, model);
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 6u);
    bt_mesh_ext_model_set_user_data_op_pair(model, mbt_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, internal_data);

    uint32_t *queue = (uint32_t *)bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0u;
    queue[1] = 0u;

    uint8_t *cli = (uint8_t *)bt_mesh_ext_calloc(128u);
    if (cli == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(internal_data);
        return -12;
    }

    *(void **)(cli + 56) = bt_mesh_ext_calloc((size_t)*(const uint16_t *)(bt_mesh_ext_config_get() + 36) * 44u);
    if (*(void **)(cli + 56) == NULL) {
        __assert_func("", 2794, __func__, "");
    }

    *(void **)(cli + 60) = bt_mesh_ext_calloc((size_t)*(const uint16_t *)(bt_mesh_ext_config_get() + 36) * 4u);
    if (*(void **)(cli + 60) == NULL) {
        __assert_func("", 2798, __func__, "");
    }

    *(void **)(cli + 64) = bt_mesh_ext_calloc((size_t)*(const uint16_t *)(bt_mesh_ext_config_get() + 36) * 20u);
    if (*(void **)(cli + 64) == NULL) {
        __assert_func("", 2802, __func__, "");
    }

    *(void **)(cli + 112) = bt_mesh_ext_calloc((size_t)*(const uint16_t *)(bt_mesh_ext_config_get() + 36) * 12u);
    if (*(void **)(cli + 112) == NULL) {
        __assert_func("", 2806, __func__, "");
    }

    *(void **)(cli + 120) = bt_mesh_ext_calloc((size_t)*(const uint16_t *)(bt_mesh_ext_config_get() + 36) * 4u);
    if (*(void **)(cli + 120) == NULL) {
        __assert_func("", 2810, __func__, "");
    }

    *(uint16_t *)(cli + 28) = 0xffffu;
    *(uint16_t *)(cli + 36) = 0xffffu;
    cli[52] = 0xffu;
    *(uint16_t *)(cli + 68) = 0u;
    *(uint16_t *)(cli + 70) = 0xffffu;
    *(void **)(cli + 0) = model;
    *(uint16_t *)(cli + 72) = 0u;

    bt_mesh_ext_model_set_user_data_vendor_data(model, cli);

    mbt_cli_lock = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[43]);
    if (mbt_cli_lock == NULL) {
        __assert_func("", 2826, __func__, "");
    }

    bt_mesh_ext_mutex_create(mbt_cli_lock);
    return 0;
}
