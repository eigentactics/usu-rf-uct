/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;

extern int bt_mesh_ext_model_in_primary(struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(
    struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data_queue(
    struct bt_mesh_model *model);
extern void bt_mesh_ext_model_set_user_data_model(
    struct bt_mesh_model *model, struct bt_mesh_model *value);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(
    struct bt_mesh_model *model, size_t count);
extern void bt_mesh_ext_model_set_user_data_op_pair(
    struct bt_mesh_model *model, const void *pairs);
extern void bt_mesh_ext_model_set_user_data_internal_data(
    struct bt_mesh_model *model, void *data);
extern void bt_mesh_ext_model_set_key(
    struct bt_mesh_model *model, unsigned int index, uint16_t key);

extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_mutex_create(void *lock);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern _Noreturn void __assert_func(
    const char *file, int line, const char *function, const char *expression);

/*
 * Link against the retained data from sar_cli.c.o, not its original
 * sar_cli_init. Expose sar_op_pair and sar_client_lock if they are local,
 * and export sar_cli_lcN as an alias of that member's .LCN. The listing
 * shows the literal relocations but not their contents. In particular,
 * sar_client_lock must be the original shared slot, not a new variable.
 */
extern const unsigned char sar_op_pair[];
extern void *sar_client_lock;
static const char sar_cli_lc8[] = "sar_client_lock";
static const char sar_cli_lc9[] = "./core/sar_cli.c";

typedef uint32_t queue_word __attribute__((__may_alias__));

int sar_cli_init(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid SAR Config Client model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("SAR Config Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No SAR Config Client context provided");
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
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 4);
    bt_mesh_ext_model_set_user_data_op_pair(model, sar_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, data);

    volatile queue_word *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;

    bt_mesh_ext_model_set_key(model, 0, UINT16_C(0xfffe));

    void *lock = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[43]);
    sar_client_lock = lock;
    if (lock == NULL) {
        __assert_func(sar_cli_lc9, 266, __func__, sar_cli_lc8);
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
