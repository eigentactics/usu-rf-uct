/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_ext_model_set_key(struct bt_mesh_model *model,
                                      unsigned int index, uint16_t key);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies the log strings by relocation but does not
 * include their bytes. To preserve the error logs exactly, supply these
 * three arrays from the original object's .LC0, .LC1, and .LC2.
 */

int agg_srv_init(struct bt_mesh_model *model)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Opcodes Aggregator Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Opcodes Aggregator Server only allowed in primary element");
        return -22;
    }

    struct bt_mesh_model **model_slot =
        bt_mesh_ext_model_get_user_data(model);

    if (model_slot == NULL) {
        bt_mesh_lib_log_error("No Opcodes Aggregator Server context provided");
        return -22;
    }

    bt_mesh_ext_model_set_key(model, 0, UINT16_C(0xfffe));
    *model_slot = model;
    return 0;
}
