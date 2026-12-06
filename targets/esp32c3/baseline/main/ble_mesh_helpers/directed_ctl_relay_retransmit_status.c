/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);

void directed_ctl_relay_retransmit_status(void *model, void *ctx, void *buf)
{
    uint8_t retransmit = bt_mesh_ext_buf_simple_pull_u8(buf);
    df_client_recv(model, ctx, &retransmit, sizeof(retransmit));
}
