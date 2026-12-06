/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct rssi_threshold_status_payload {
    uint8_t status;
    uint8_t default_rssi_threshold;
};

_Static_assert(sizeof(struct rssi_threshold_status_payload) == 2, "payload size");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);

void rssi_threshold_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) struct rssi_threshold_status_payload status = {0};

    status.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    status.default_rssi_threshold = bt_mesh_ext_buf_simple_pull_u8(buf);

    df_client_recv(model, ctx, &status, sizeof(status));
}
