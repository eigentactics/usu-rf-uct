/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct directed_pub_policy_status_payload {
    uint8_t status;
    uint8_t policy;
    uint16_t net_idx;
    uint16_t elem_addr;
    uint16_t mod_id;
};

_Static_assert(sizeof(struct directed_pub_policy_status_payload) == 8, "payload size");
_Static_assert(offsetof(struct directed_pub_policy_status_payload, elem_addr) == 4, "elem_addr offset");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *buf);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);

void directed_pub_policy_status(void *model, void *ctx, struct net_buf_simple *buf)
{
    _Alignas(4) struct directed_pub_policy_status_payload status = {0};

    status.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.policy = (uint8_t)bt_mesh_ext_buf_simple_pull_le16(buf);
    status.net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);

    if (buf->len > 3u) {
        status.elem_addr = bt_mesh_ext_buf_simple_pull_le16(buf);
    } else {
        status.elem_addr = UINT16_MAX;
    }

    status.mod_id = bt_mesh_ext_buf_simple_pull_le16(buf);

    df_client_recv(model, ctx, &status, sizeof(status));
}
