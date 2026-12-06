/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern int send_rpr_link_report(void *srv, uint32_t status);

int bt_mesh_rpr_srv_send_link_report(void *model, uint32_t status)
{
    void *srv = bt_mesh_ext_model_get_user_data(model);
    return send_rpr_link_report(srv, status);
}
