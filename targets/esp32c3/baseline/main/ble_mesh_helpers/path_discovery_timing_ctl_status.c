/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct path_discovery_timing_ctl_status_payload {
    uint16_t path_monitoring_interval;
    uint16_t path_disc_retry_interval;
    uint8_t flags;
    uint8_t pad5;
};

_Static_assert(sizeof(struct path_discovery_timing_ctl_status_payload) == 6, "payload size");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);

void path_discovery_timing_ctl_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) struct path_discovery_timing_ctl_status_payload status = {0};

    status.path_monitoring_interval = bt_mesh_ext_buf_simple_pull_le16(buf);
    status.path_disc_retry_interval = bt_mesh_ext_buf_simple_pull_le16(buf);
    status.flags = (uint8_t)(bt_mesh_ext_buf_simple_pull_u8(buf) & 3u);

    df_client_recv(model, ctx, &status, sizeof(status));
}
