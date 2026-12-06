/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct path_echo_interval_status_payload {
    uint8_t status;
    uint8_t pad1;
    uint16_t net_idx;
    uint8_t unicast_echo_interval;
    uint8_t multicast_echo_interval;
};

_Static_assert(sizeof(struct path_echo_interval_status_payload) == 6, "payload size");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);

void path_echo_interval_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) struct path_echo_interval_status_payload status = {0};

    status.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    status.unicast_echo_interval = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.multicast_echo_interval = bt_mesh_ext_buf_simple_pull_u8(buf);

    df_client_recv(model, ctx, &status, sizeof(status));
}
