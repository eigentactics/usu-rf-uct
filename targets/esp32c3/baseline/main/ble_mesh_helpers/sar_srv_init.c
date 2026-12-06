/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

struct bt_mesh_model;

extern bool bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_ext_model_set_key(struct bt_mesh_model *model,
                                     uint16_t index, uint16_t key);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly names the log strings but does not contain their bytes.
 * For exact error logging, export the original .LC4, .LC5, and .LC6 data
 * under these respective names when linking this replacement.
 */

int sar_srv_init(struct bt_mesh_model *model)
{
    if (model == 0) {
        bt_mesh_lib_log_error("Invalid SAR Config Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("SAR Config Server only allowed in primary element");
        return -22;
    }

    struct bt_mesh_model **model_slot =
        bt_mesh_ext_model_get_user_data(model);
    if (model_slot == 0) {
        bt_mesh_lib_log_error("No SAR Config Server context provided");
        return -22;
    }

    bt_mesh_ext_model_set_key(model, 0, 0xfffe);
    *model_slot = model;
    return 0;
}
