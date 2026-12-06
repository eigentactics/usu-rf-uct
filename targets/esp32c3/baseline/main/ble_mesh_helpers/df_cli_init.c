/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *df_client_lock;
extern const unsigned char df_op_pair[];

extern int bt_mesh_ext_model_in_primary(const void *model);
extern void *bt_mesh_ext_model_get_user_data(const void *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(const void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_model_set_user_data_model(void *model, void *value);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(void *model, size_t count);
extern void bt_mesh_ext_model_set_user_data_op_pair(void *model, const void *pairs);
extern void bt_mesh_ext_model_set_user_data_internal_data(void *model, void *data);
extern void *bt_mesh_ext_model_get_user_data_internal_data_queue(void *model);
extern void bt_mesh_ext_model_set_key(void *model, uint16_t index, uint16_t key);
extern void bt_mesh_ext_mutex_create(void *lock);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

typedef uint32_t queue_word __attribute__((__may_alias__));

int df_cli_init(void *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Directed Forwarding Client model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Directed Forwarding Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Directed Forwarding Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_lib_log_warn("%s, Already", __func__);
        return -120;
    }

    const uint8_t *cfg = bt_mesh_ext_config_get();
    void *internal = bt_mesh_ext_calloc(cfg[41]);
    if (internal == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_set_user_data_model(model, model);
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 34);
    bt_mesh_ext_model_set_user_data_op_pair(model, df_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, internal);

    volatile queue_word *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;

    bt_mesh_ext_model_set_key(model, 0, 0xfffe);

    cfg = bt_mesh_ext_config_get();
    void *lock = bt_mesh_ext_calloc(cfg[43]);
    df_client_lock = lock;
    if (lock == NULL) {
        bt_mesh_ext_free(internal);
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
