/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

extern const void *bt_mesh_ext_comp_get(void);
extern uint32_t bt_mesh_ext_comp_get_elem_count(const void *comp);
extern void *bt_mesh_ext_comp_get_elem(const void *comp, uint8_t idx);
extern void *bt_mesh_ext_model_find(void *elem, uint16_t id);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void *find_rpr_srv_with_condition(const void *cond, bool (*pred)(const void *, const void *))
{
    if (cond == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return NULL;
    }

    const void *comp = bt_mesh_ext_comp_get();
    if (comp == NULL) {
        bt_mesh_lib_log_error("Invalid device composition");
        return NULL;
    }

    for (uint32_t i = 0; i < bt_mesh_ext_comp_get_elem_count(comp); i++) {
        void *elem = bt_mesh_ext_comp_get_elem(comp, (uint8_t)i);
        void *model = bt_mesh_ext_model_find(elem, 4);
        if (model != NULL) {
            void *srv = bt_mesh_ext_model_get_user_data(model);
            if (srv == NULL) {
                bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
            } else if (pred(srv, cond)) {
                return srv;
            }
        }
    }

    return NULL;
}
