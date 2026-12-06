/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bridging_table_payload {
    uint8_t status;
    uint8_t directions;
    uint16_t net_idx1;
    uint16_t net_idx2;
    uint16_t addr1;
    uint16_t addr2;
};

struct bridging_table_local {
    uint16_t key_idx1;
    uint16_t key_idx2;
    struct bridging_table_payload payload;
};

_Static_assert(offsetof(struct bridging_table_payload, status) == 0, "status offset");
_Static_assert(offsetof(struct bridging_table_payload, directions) == 1, "directions offset");
_Static_assert(offsetof(struct bridging_table_payload, net_idx1) == 2, "net_idx1 offset");
_Static_assert(offsetof(struct bridging_table_payload, net_idx2) == 4, "net_idx2 offset");
_Static_assert(offsetof(struct bridging_table_payload, addr1) == 6, "addr1 offset");
_Static_assert(offsetof(struct bridging_table_payload, addr2) == 8, "addr2 offset");
_Static_assert(sizeof(struct bridging_table_payload) == 10, "payload size");
_Static_assert(offsetof(struct bridging_table_local, key_idx2) == 2, "second key offset");
_Static_assert(offsetof(struct bridging_table_local, payload) == 4, "payload offset");

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void bt_mesh_ext_key_idx_unpack(void *buf, uint16_t *first, uint16_t *second);

/* Forward the 32-bit a0 result of the last call on each path. */
extern int bt_mesh_lib_log_error(const char *format, ...);
extern int brc_client_recv(void *model, void *ctx, void *payload, size_t len);

int bridging_table_status(void *model, void *ctx, void *buf)
{
    _Alignas(4) struct bridging_table_local local = {
        .key_idx1 = UINT16_MAX,
        .key_idx2 = UINT16_MAX,
        .payload = {0},
    };

    local.payload.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    local.payload.directions = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (local.payload.directions > 2) {
        return bt_mesh_lib_log_error("Invalid bridge direction 0x%02x", (int)local.payload.directions);
    }

    bt_mesh_ext_key_idx_unpack(buf, &local.key_idx1, &local.key_idx2);
    local.payload.net_idx1 = local.key_idx1;
    local.payload.net_idx2 = local.key_idx2;

    local.payload.addr1 = bt_mesh_ext_buf_simple_pull_le16(buf);
    local.payload.addr2 = bt_mesh_ext_buf_simple_pull_le16(buf);

    if ((local.payload.addr1 & 0x8000u) != 0 ||
        local.payload.addr2 == UINT16_MAX) {
        return bt_mesh_lib_log_error("Invalid bridge addresses, 1: 0x%04x, 2: 0x%04x", (int)local.payload.addr1,
                                    (int)local.payload.addr2);
    }

    return brc_client_recv(model, ctx, &local.payload, sizeof local.payload);
}
