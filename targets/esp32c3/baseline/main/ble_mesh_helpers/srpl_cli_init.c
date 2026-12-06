/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4 &&
               sizeof(long) == 4 && sizeof(size_t) == 4,
               "srpl_cli_init requires ILP32");

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data_internal_data(
    const struct bt_mesh_model *model);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_model_set_user_data_model(
    const struct bt_mesh_model *model, const struct bt_mesh_model *user_model);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(
    const struct bt_mesh_model *model, size_t count);
extern void bt_mesh_ext_model_set_user_data_op_pair(
    const struct bt_mesh_model *model, const void *pairs);
extern void bt_mesh_ext_model_set_user_data_internal_data(
    const struct bt_mesh_model *model, void *data);
extern void *bt_mesh_ext_model_get_user_data_internal_data_queue(
    const struct bt_mesh_model *model);
extern void bt_mesh_ext_mutex_create(void *lock);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                   const char *function,
                                   const char *expression);

/*
 * The listing does not include the referenced data. For a separate-object
 * replacement, expose the original table and shared lock slot under the names
 * below, and bind srpl_cli_lc1 through srpl_cli_lc7 to the exact bytes of
 * .LC1 through .LC7 from srpl_cli.c.o. Do not create a second lock slot.
 */
extern const unsigned char srpl_op_pair[];
extern void *srpl_client_lock;
extern const char srpl_cli_lc1[];
static const char srpl_cli_lc6[] = "srpl_client_lock";
static const char srpl_cli_lc7[] = "./core/srpl_cli.c";

/* Access the opaque queue as two RV32 words, regardless of its C field types. */
typedef uint32_t queue_word __attribute__((__may_alias__));

int srpl_cli_init(const struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Solicitation PDU RPL Client model");
        return -22;
    }
    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Solicitation PDU RPL Client only allowed in primary element");
        return -22;
    }
    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Solicitation PDU RPL Client context provided");
        return -22;
    }
    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_lib_log_warn("%s, Already", __func__);
        return -120;
    }

    void *internal = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[41]);
    if (internal == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_set_user_data_model(model, model);
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 1);
    bt_mesh_ext_model_set_user_data_op_pair(model, srpl_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, internal);

    volatile queue_word *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;

    void *lock = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[43]);
    srpl_client_lock = lock;
    if (lock == NULL) {
        __assert_func(srpl_cli_lc7, 183, __func__, srpl_cli_lc6);
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
