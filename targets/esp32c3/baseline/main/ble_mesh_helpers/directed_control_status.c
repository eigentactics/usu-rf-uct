/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct directed_control_status_payload {
    uint8_t status;
    uint8_t pad1;
    uint16_t net_idx;
    uint8_t directed_forwarding;
    uint8_t directed_relay;
    uint8_t directed_proxy;
    uint8_t directed_proxy_use_default;
    uint8_t directed_friend;
    uint8_t pad9;
};

_Static_assert(sizeof(struct directed_control_status_payload) == 10, "payload size");
_Static_assert(offsetof(struct directed_control_status_payload, net_idx) == 2, "net_idx offset");
_Static_assert(offsetof(struct directed_control_status_payload, directed_forwarding) == 4, "df offset");
_Static_assert(offsetof(struct directed_control_status_payload, directed_friend) == 8, "friend offset");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);

void directed_control_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) struct directed_control_status_payload status = {0};

    status.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    status.directed_forwarding = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.directed_relay = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.directed_proxy = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.directed_proxy_use_default = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.directed_friend = bt_mesh_ext_buf_simple_pull_u8(buf);

    df_client_recv(model, ctx, &status, sizeof(status));
}
