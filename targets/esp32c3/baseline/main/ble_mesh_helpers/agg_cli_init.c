/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/*
 * Link against the original data. The disassembly gives the log string
 * relocations but not their contents, so bind agg_cli_lc2 and agg_cli_lc4
 * through agg_cli_lc8 to .LC2 and .LC4 through .LC8, respectively, in
 * agg_cli.c.o. Bind agg_cli_func_name to __func__.0 in that same member.
 * If agg_op_pair or agg_client_lock is local, expose the original symbol
 * rather than defining a new object. In particular, other code must
 * continue to share the original agg_client_lock storage.
 */
extern const char agg_cli_lc2[];
extern const char agg_cli_lc4[];
extern const char agg_cli_lc8[];
static const char agg_cli_func_name[] = "agg_cli_init";
extern const unsigned char agg_op_pair[];
extern void *agg_client_lock;

extern bool bt_mesh_ext_model_in_primary(const void *model);
extern void *bt_mesh_ext_model_get_user_data(const void *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(const void *model);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);

extern void bt_mesh_ext_model_set_user_data_model(void *model, void *value);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(void *model,
                                                        size_t size);
extern void bt_mesh_ext_model_set_user_data_op_pair(void *model,
                                                   const void *pairs);
extern void bt_mesh_ext_model_set_user_data_internal_data(void *model,
                                                         void *data);
extern void *bt_mesh_ext_model_get_user_data_internal_data_queue(void *model);
extern void bt_mesh_ext_model_set_key(void *model, unsigned int index,
                                      uint16_t key);
extern void bt_mesh_ext_mutex_create(void *lock);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_lib_log_warn(const char *format, ...);

/* The two queue fields are cleared by separate RV32 word stores. */
typedef uint32_t queue_word_t __attribute__((__may_alias__));

int agg_cli_init(void *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Opcodes Aggregator Client model");
        return -22;
    }
    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Opcodes Aggregator Client only allowed in primary element");
        return -22;
    }
    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Opcodes Aggregator Client context provided");
        return -22;
    }
    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_lib_log_warn("%s, Already", __func__);
        return -120;
    }

    const unsigned char *config = bt_mesh_ext_config_get();
    void *data = bt_mesh_ext_calloc(config[41]);
    if (data == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", agg_cli_func_name);
        return -12;
    }

    bt_mesh_ext_model_set_user_data_model(model, model);
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 1);
    bt_mesh_ext_model_set_user_data_op_pair(model, agg_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, data);

    volatile queue_word_t *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;
    bt_mesh_ext_model_set_key(model, 0, 0xfffe);

    config = bt_mesh_ext_config_get();
    void *lock = bt_mesh_ext_calloc(config[43]);
    agg_client_lock = lock;
    if (lock == NULL) {
        /* The original frees data without clearing the model's pointer. */
        bt_mesh_ext_free(data);
        bt_mesh_lib_log_warn("AggLcAlocFail");
        return -12;
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
