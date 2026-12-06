/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly gives relocation names, but not the bytes of .LC1–.LC7.
 * For exact logging and assertion behavior, export those literals from the
 * pinned member under the names below. Also retain odp_op_pair and the
 * original shared odp_client_lock storage, exporting them if they are local.
 * Link that data with this replacement, not a second definition of odp_cli_init.
 */
static const char lock_assert_expr[] = "odp_client_lock";
static const char lock_assert_file[] = "./core/odp_cli.c";

extern const unsigned char odp_op_pair[];
extern void *odp_client_lock;

extern bool bt_mesh_ext_model_in_primary(const void *model);
extern void *bt_mesh_ext_model_get_user_data(const void *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(const void *model);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_model_set_user_data_model(void *model, void *value);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(void *model,
                                                        unsigned int count);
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
extern _Noreturn void __assert_func(const char *file, int line,
                                   const char *function, const char *expr);

typedef uint32_t queue_word __attribute__((__may_alias__));

int odp_cli_init(void *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid On-Demand Private Proxy Client model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("On-Demand Private Proxy Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No On-Demand Private Proxy Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_lib_log_warn("%s, Already", __func__);
        return -120;
    }

    const unsigned char *config = bt_mesh_ext_config_get();
    void *internal = bt_mesh_ext_calloc(config[41]);
    if (internal == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_set_user_data_model(model, model);
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 2);
    bt_mesh_ext_model_set_user_data_op_pair(model, odp_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, internal);

    volatile queue_word *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;

    bt_mesh_ext_model_set_key(model, 0, UINT16_C(0xfffe));

    config = bt_mesh_ext_config_get();
    void *lock = bt_mesh_ext_calloc(config[43]);
    odp_client_lock = lock;
    if (lock == NULL) {
        __assert_func(lock_assert_file, 184, __func__, lock_assert_expr);
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
