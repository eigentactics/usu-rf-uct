/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/*
 * RV32 ILP32 replacement for brc_cli_init. The disassembly identifies the
 * data relocations but does not include the referenced data. When linking,
 * expose the original .LC* objects, brc_op_pair, and brc_client_lock under
 * the names below if they are local to the archive member. Keep the original
 * data definitions, but exclude or rename the original brc_cli_init.
 */
static const char lock_assert_expr[] = "brc_client_lock";
static const char lock_assert_file[] = "./core/brc_cli.c";

extern const unsigned char brc_op_pair[];
extern void *brc_client_lock;

extern bool bt_mesh_ext_model_in_primary(const void *model);
extern void *bt_mesh_ext_model_get_user_data(const void *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(const void *model);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);

extern void bt_mesh_ext_model_set_user_data_model(void *model, void *value);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(void *model, size_t count);
extern void bt_mesh_ext_model_set_user_data_op_pair(void *model, const void *pairs);
extern void bt_mesh_ext_model_set_user_data_internal_data(void *model, void *data);
extern void *bt_mesh_ext_model_get_user_data_internal_data_queue(void *model);
extern void bt_mesh_ext_model_set_key(void *model, uint16_t index, uint16_t key);
extern void bt_mesh_ext_mutex_create(void *lock);

extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                    const char *function, const char *expression);

typedef uint32_t queue_word __attribute__((__may_alias__));

int brc_cli_init(void *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Bridge Configuration Client model is NULL");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Bridge Configuration Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Bridge Configuration Client context provided");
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
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 7);
    bt_mesh_ext_model_set_user_data_op_pair(model, brc_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, internal);

    volatile queue_word *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;

    bt_mesh_ext_model_set_key(model, 0, 0xfffe);

    config = bt_mesh_ext_config_get();
    void *lock = bt_mesh_ext_calloc(config[43]);
    brc_client_lock = lock;
    if (lock == NULL) {
        __assert_func(lock_assert_file, 479, __func__, lock_assert_expr);
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
