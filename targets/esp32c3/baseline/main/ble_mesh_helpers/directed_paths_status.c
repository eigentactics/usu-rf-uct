/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct directed_paths_status_payload {
    uint16_t two_way_path;
    uint16_t forward_number;
    uint16_t backward_number;
    uint16_t reserved;
};

_Static_assert(sizeof(struct directed_paths_status_payload) == 8, "payload size");

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);

void directed_paths_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) struct directed_paths_status_payload status = {0};

    status.two_way_path = bt_mesh_ext_buf_simple_pull_le16(buf);
    status.forward_number = bt_mesh_ext_buf_simple_pull_le16(buf);
    status.backward_number = bt_mesh_ext_buf_simple_pull_le16(buf);
    status.reserved = bt_mesh_ext_buf_simple_pull_le16(buf);

    df_client_recv(model, ctx, &status, sizeof(status));
}
