/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_elem;

struct __attribute__((__may_alias__)) srpl_config_layout {
    uint32_t reserved_0;
    uint32_t flags;
};

struct __attribute__((__may_alias__)) srpl_user_data_layout {
    struct bt_mesh_model *model;
};

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 pointers required");
_Static_assert(offsetof(struct srpl_config_layout, flags) == 4,
               "Unexpected config flags offset");
_Static_assert(offsetof(struct srpl_user_data_layout, model) == 0,
               "Unexpected user data model offset");

extern int bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern const struct srpl_config_layout *bt_mesh_ext_config_get(void);
extern struct bt_mesh_elem *bt_mesh_ext_model_elem(struct bt_mesh_model *model);
extern struct bt_mesh_model *bt_mesh_ext_model_find(const struct bt_mesh_elem *elem,
                                                    uint16_t id);
extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *model);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_lib_log_warn(const char *format, ...);

int srpl_srv_init(struct bt_mesh_model *model)
{
    const struct srpl_config_layout *config;
    struct srpl_user_data_layout *user_data;

    if (model == NULL) {
        bt_mesh_lib_log_error("Invalid Solicitation PDU RPL Server model"); /* .LC3 */
        return -22;
    }

    if (bt_mesh_ext_model_in_primary(model) == 0) {
        bt_mesh_lib_log_error("Solicitation PDU RPL Server only allowed in primary element"); /* .LC4 */
        return -22;
    }

    config = bt_mesh_ext_config_get();
    if ((config->flags & 1u) == 0u ||
        bt_mesh_ext_model_find(bt_mesh_ext_model_elem(model), 12) == NULL) {
        bt_mesh_lib_log_warn("Extend, but On-Demand Private Proxy Server not present!"); /* .LC6 */
    }

    user_data = bt_mesh_ext_model_get_user_data(model);
    if (user_data == NULL) {
        bt_mesh_lib_log_error("No Solicitation PDU RPL Server context provided"); /* .LC5 */
        return -22;
    }

    user_data->model = model;
    return 0;
}
