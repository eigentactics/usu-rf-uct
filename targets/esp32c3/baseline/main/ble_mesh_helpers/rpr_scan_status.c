/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern int rpr_client_recv(void *model, void *ctx, void *data, size_t len);

int rpr_scan_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) uint8_t status[4] = {0};

    status[0] = bt_mesh_ext_buf_simple_pull_u8(buf);
    status[1] = bt_mesh_ext_buf_simple_pull_u8(buf);
    status[2] = bt_mesh_ext_buf_simple_pull_u8(buf);
    status[3] = bt_mesh_ext_buf_simple_pull_u8(buf);

    return rpr_client_recv(model, ctx, status, sizeof status);
}
