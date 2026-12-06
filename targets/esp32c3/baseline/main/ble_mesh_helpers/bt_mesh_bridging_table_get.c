/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct mesh_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *base;
};

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct mesh_buf_simple, len) == 4, "buffer ABI");
_Static_assert(offsetof(struct mesh_buf_simple, size) == 6, "buffer ABI");
_Static_assert(offsetof(struct mesh_buf_simple, base) == 8, "buffer ABI");
_Static_assert(sizeof(struct mesh_buf_simple) == 12, "buffer ABI");

struct k_work;
typedef void (*mesh_timeout_fn)(struct k_work *);

extern void bt_mesh_ext_model_msg_init(struct mesh_buf_simple *, uint32_t);
extern void bt_mesh_ext_key_idx_pack(struct mesh_buf_simple *, uint16_t,
                                    uint16_t);
extern void bt_mesh_ext_buf_simple_add_le16(struct mesh_buf_simple *, uint16_t);
extern int bt_mesh_ext_client_send_msg(void *, struct mesh_buf_simple *, bool,
                                       mesh_timeout_fn);
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * Link-time bindings to the original member are required: w60_brc_cli_timeout_handler
 * must resolve to the original callback, and the two arrays must alias the
 * original .LC0 and .LC16 strings. The listing does not contain their
 * contents. If these symbols are local, expose them as part of the link
 * integration; an unmodified archive cannot resolve local symbols by name
 * from this translation unit.
 */
extern void w60_brc_cli_timeout_handler(struct k_work *);

int bt_mesh_bridging_table_get(void *param, uint16_t net_idx1,
                               uint16_t net_idx2, uint16_t start_idx)
{
    if (param == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (((uint32_t)net_idx1 | (uint32_t)net_idx2) >= 0x1000u) {
        bt_mesh_lib_log_error("Invalid Bridge NetKeyIndex");
        return -22;
    }

    _Alignas(8) uint8_t storage[11];
    struct mesh_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .base = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x80b9u);
    bt_mesh_ext_key_idx_pack(&msg, net_idx1, net_idx2);
    bt_mesh_ext_buf_simple_add_le16(&msg, start_idx);
    return bt_mesh_ext_client_send_msg(param, &msg, true, w60_brc_cli_timeout_handler);
}
