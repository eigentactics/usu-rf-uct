/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;

extern int bt_mesh_ext_model_in_primary(const struct bt_mesh_model *);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *);
extern void *bt_mesh_ext_model_get_user_data_internal_data(
    const struct bt_mesh_model *);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_model_set_user_data_model(
    struct bt_mesh_model *, struct bt_mesh_model *);
extern void bt_mesh_ext_model_set_user_data_op_pair_size(
    struct bt_mesh_model *, size_t);
extern void bt_mesh_ext_model_set_user_data_op_pair(
    struct bt_mesh_model *, const void *);
extern void bt_mesh_ext_model_set_user_data_internal_data(
    struct bt_mesh_model *, void *);
extern void *bt_mesh_ext_model_get_user_data_internal_data_queue(
    const struct bt_mesh_model *);
extern void bt_mesh_ext_model_set_key(
    struct bt_mesh_model *, unsigned int, uint16_t);
extern void bt_mesh_ext_mutex_create(void *);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern _Noreturn void __assert_func(const char *, int, const char *,
                                   const char *);

/*
 * Bind these names to the original table and shared lock slot. If either
 * symbol is object-local, it must be exposed when integrating this replacement.
 */
extern const unsigned char lcd_op_pair[];
extern void *lcd_client_lock;

/*
 * The listing gives relocations but not literal contents. Supply these arrays
 * with the exact NUL-terminated bytes from the corresponding .LC1–.LC7
 * literals in lcd_cli.c.o.
 */
static const char lcd_cli_init_lc6[] = "lcd_client_lock";
static const char lcd_cli_init_lc7[] = "./core/lcd_cli.c";

typedef uint32_t queue_word_t __attribute__((__may_alias__));

int lcd_cli_init(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Large Comp Data Client model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Large Comp Data Client only allowed in primary element");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No Large Comp Data Client context provided");
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data_internal_data(model) != NULL) {
        bt_mesh_lib_log_warn("%s, Already", __func__);
        return -120;
    }

    const unsigned char *config = bt_mesh_ext_config_get();
    void *internal_data = bt_mesh_ext_calloc(config[41]);
    if (internal_data == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_model_set_user_data_model(model, model);
    bt_mesh_ext_model_set_user_data_op_pair_size(model, 2);
    bt_mesh_ext_model_set_user_data_op_pair(model, lcd_op_pair);
    bt_mesh_ext_model_set_user_data_internal_data(model, internal_data);

    volatile queue_word_t *queue =
        bt_mesh_ext_model_get_user_data_internal_data_queue(model);
    queue[0] = 0;
    queue[1] = 0;

    bt_mesh_ext_model_set_key(model, 0, UINT16_C(0xfffe));

    config = bt_mesh_ext_config_get();
    void *lock = bt_mesh_ext_calloc(config[43]);
    lcd_client_lock = lock;
    if (lock == NULL) {
        __assert_func(lcd_cli_init_lc7, 219, __func__, lcd_cli_init_lc6);
    }

    bt_mesh_ext_mutex_create(lock);
    return 0;
}
