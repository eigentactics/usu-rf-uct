/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes at .LC7 through .LC12.
 * Bind the prb_cli_lcN names below to the corresponding original strings.
 * prb_op_pair and prb_client_lock must refer to the original table and
 * shared lock slot, respectively. If those symbols are local in the
 * archive member, expose them when integrating this replacement.
 */
static const char prb_cli_lc11[] = "prb_client_lock";
static const char prb_cli_lc12[] = "./core/prb_cli.c";
extern const unsigned char prb_op_pair[];
extern void *prb_client_lock;

extern bool bt_mesh_ext_model_in_primary(void *model);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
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
extern void bt_mesh_lib_log_error(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                    const char *function,
                                    const char *expression);

/* The queue layout is opaque here; the original clears two aligned words. */
typedef uint32_t queue_word __attribute__((__may_alias__));

int prb_cli_init(void *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Private Beacon Client model is NULL");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Private Beacon Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Private Beacon Client context provided");
        return -22;
    }

    const unsigned char *config = bt_mesh_ext_config_get();
    void *data = bt_mesh_ext_calloc(config[41]);
    if (data == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_set_user_data_model(model, model);
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 6);
    bt_mesh_ext_model_set_user_data_op_pair(model, prb_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, data);

    volatile queue_word *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;

    bt_mesh_ext_model_set_key(model, 0, 0xfffe);

    config = bt_mesh_ext_config_get();
    void *lock = bt_mesh_ext_calloc(config[43]);
    prb_client_lock = lock;
    if (lock == NULL) {
        __assert_func(prb_cli_lc12, 322, __func__, prb_cli_lc11);
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
