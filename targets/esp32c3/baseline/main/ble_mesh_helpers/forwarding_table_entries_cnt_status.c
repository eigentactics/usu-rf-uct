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

struct forwarding_table_entries_cnt_status_payload {
    uint8_t status;
    uint8_t pad1;
    uint16_t net_idx;
    uint16_t update_id;
    uint16_t fixed_entry_cnt;
    uint16_t non_fixed_entry_cnt;
};

_Static_assert(sizeof(struct forwarding_table_entries_cnt_status_payload) == 10, "payload size");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *buf);
extern void df_client_recv(void *model, void *ctx, const void *data, size_t len);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

void forwarding_table_entries_cnt_status(void *model, void *ctx, struct net_buf_simple *buf)
{
    _Alignas(4) struct forwarding_table_entries_cnt_status_payload status = {0};

    status.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    if ((status.status == 0u && buf->len != 8u) ||
        (status.status != 0u && buf->len != 2u)) {
        bt_mesh_lib_log_warn("Invalid Forward Table Entries Count Status (len %d)", buf->len);
        return;
    }

    status.net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (status.status == 0u) {
        status.update_id = bt_mesh_ext_buf_simple_pull_le16(buf);
        status.fixed_entry_cnt = bt_mesh_ext_buf_simple_pull_le16(buf);
        status.non_fixed_entry_cnt = bt_mesh_ext_buf_simple_pull_le16(buf);
    }

    df_client_recv(model, ctx, &status, sizeof(status));
}
