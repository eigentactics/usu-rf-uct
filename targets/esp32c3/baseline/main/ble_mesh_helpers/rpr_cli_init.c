/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(void *model);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_model_set_user_data_model(void *model, void *value);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(void *model,
                                                        size_t count);
extern void bt_mesh_ext_model_set_user_data_op_pair(void *model,
                                                   const void *pairs);
extern void bt_mesh_ext_model_set_user_data_internal_data(void *model,
                                                         void *data);
extern void *bt_mesh_ext_model_get_user_data_internal_data_queue(void *model);
extern void bt_mesh_ext_model_set_key(void *model, unsigned int index,
                                      uint16_t key);
extern void bt_mesh_ext_mutex_create(void *lock);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * Bind these references to the original object's data symbols, making
 * local symbols link-visible as needed. The disassembly does not include
 * the format string bytes or the opcode table contents. In particular,
 * rpr_client_lock must be the original shared slot, not a private copy.
 */
extern const unsigned char rpr_op_pair[];
extern void *rpr_client_lock;

typedef uint32_t queue_word_t __attribute__((__may_alias__));

int rpr_cli_init(void *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Remote Provisioning Client model");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Remote Provisioning Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_lib_log_warn("%s, Already", __func__);
        return -120;
    }

    void *data = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[41]);
    if (data == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_set_user_data_model(model, model);
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 7);
    bt_mesh_ext_model_set_user_data_op_pair(model, rpr_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, data);

    volatile queue_word_t *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;

    bt_mesh_ext_model_set_key(model, 0, UINT16_C(0xfffe));

    void *lock = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[43]);
    rpr_client_lock = lock;
    if (lock == NULL) {
        /* The original frees data without clearing the model's slot. */
        bt_mesh_ext_free(data);
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
