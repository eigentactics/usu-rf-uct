/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct mesh_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *base;
};

_Static_assert(sizeof(struct mesh_buf_simple) == 12, "RV32 buffer ABI");
_Static_assert(offsetof(struct mesh_buf_simple, len) == 4, "RV32 buffer ABI");
_Static_assert(offsetof(struct mesh_buf_simple, size) == 6, "RV32 buffer ABI");
_Static_assert(offsetof(struct mesh_buf_simple, base) == 8, "RV32 buffer ABI");

struct k_work;
typedef void (*mesh_timeout_fn)(struct k_work *);

/* Bind to brc_cli.c.o's original callback. If local, expose it at link time. */
extern void w60_brc_cli_timeout_handler(struct k_work *);

extern void bt_mesh_ext_model_msg_init(struct mesh_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_le16(struct mesh_buf_simple *, uint16_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct mesh_buf_simple *, uint8_t);
extern int bt_mesh_ext_client_send_msg(void *, struct mesh_buf_simple *,
                                       _Bool, mesh_timeout_fn);

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_bridged_subnets_get(void *common, uint8_t filter,
                               uint16_t net_idx, uint8_t start_idx)
{
    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }
    if (net_idx >= 0x1000u) {
        bt_mesh_lib_log_error("Invalid Bridge NetKeyIndex");
        return -22;
    }

    _Alignas(4) uint8_t storage[9];
    struct mesh_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .base = storage,
    };
    uint16_t packed = (uint16_t)(((uint32_t)net_idx << 4) | (filter & 3u));

    bt_mesh_ext_model_msg_init(&msg, 0x80b7u);
    bt_mesh_ext_buf_simple_add_le16(&msg, packed);
    bt_mesh_ext_buf_simple_add_u8(&msg, start_idx);
    return bt_mesh_ext_client_send_msg(common, &msg, 1, w60_brc_cli_timeout_handler);
}
