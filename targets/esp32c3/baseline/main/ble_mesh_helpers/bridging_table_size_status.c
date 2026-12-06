/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct net_buf_simple;

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);
extern int brc_client_recv(const struct bt_mesh_model *model,
                           struct bt_mesh_msg_ctx *ctx,
                           void *status, size_t status_len);

int bridging_table_size_status(const struct bt_mesh_model *model,
                               struct bt_mesh_msg_ctx *ctx,
                               struct net_buf_simple *buf)
{
    uint16_t status = 0;

    status = bt_mesh_ext_buf_simple_pull_u8(buf);
    return brc_client_recv(model, ctx, &status, sizeof status);
}
