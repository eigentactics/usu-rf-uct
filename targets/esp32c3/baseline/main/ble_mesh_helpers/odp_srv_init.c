/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct bt_mesh_model;
struct bt_mesh_elem;

extern int bt_mesh_ext_model_in_primary(const struct bt_mesh_model *model);
extern const void *bt_mesh_ext_config_get(void);
extern const struct bt_mesh_elem *
bt_mesh_ext_model_elem(const struct bt_mesh_model *model);
extern struct bt_mesh_model *
bt_mesh_ext_model_find(const struct bt_mesh_elem *elem, uint16_t id);
extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *model);
extern void bt_mesh_ext_model_set_key(struct bt_mesh_model *model,
                                     unsigned int index, uint16_t key);
extern int bt_mesh_private_gatt_proxy_state_get(void);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

extern void *odp_srv;

static uint32_t odp_srv_init_config_flags(void)
{
    const unsigned char *config = bt_mesh_ext_config_get();
    uint32_t flags;

    memcpy(&flags, config + 4, sizeof flags);
    return flags;
}

int odp_srv_init(struct bt_mesh_model *model)
{
    unsigned char *srv;

    if (model == 0) {
        bt_mesh_lib_log_error("Invalid On-Demand Private Proxy Server model");
        return -22;
    }

    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("On-Demand Private Proxy Server only allowed in primary element");
        return -22;
    }

    if (!(odp_srv_init_config_flags() & UINT32_C(0x004)) ||
        bt_mesh_ext_model_find(bt_mesh_ext_model_elem(model), 10) == 0) {
        bt_mesh_lib_log_warn("Extend, but Mesh Private Beacon Server not present!");
    }

    if (!(odp_srv_init_config_flags() & UINT32_C(0x400)) ||
        bt_mesh_ext_model_find(bt_mesh_ext_model_elem(model), 20) == 0) {
        bt_mesh_lib_log_error("Corresponding Solic PDU RPL Config Server not present!");
        return -22;
    }

    srv = bt_mesh_ext_model_get_user_data(model);
    if (srv == 0) {
        bt_mesh_lib_log_error("No On-Demand Private Proxy Server context provided");
        return -22;
    }

    if (!(odp_srv_init_config_flags() & UINT32_C(0x004)) ||
        bt_mesh_private_gatt_proxy_state_get() == 2) {
        srv[4] = 0;
    }

    bt_mesh_ext_model_set_key(model, 0, UINT16_C(0xfffe));
    memcpy(srv, &model, sizeof model);
    odp_srv = srv;
    return 0;
}
