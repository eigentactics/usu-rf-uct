/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct net_buf_simple;
struct bt_mesh_odp_srv;

extern struct bt_mesh_odp_srv *odp_srv;

extern int send_on_demand_private_proxy_status(
    struct bt_mesh_model *model,
    struct bt_mesh_msg_ctx *ctx,
    uint8_t status);

int on_demand_private_proxy_get(struct bt_mesh_model *model,
                                struct bt_mesh_msg_ctx *ctx,
                                struct net_buf_simple *buf)
{
    (void)buf;
    const unsigned char *srv = (const unsigned char *)odp_srv;
    return send_on_demand_private_proxy_status(model, ctx, srv[4]);
}
