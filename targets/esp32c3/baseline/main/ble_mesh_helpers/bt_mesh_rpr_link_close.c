/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
};

_Static_assert(sizeof(void *) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(struct net_buf_simple, data) == 0 &&
               offsetof(struct net_buf_simple, len) == 4 &&
               offsetof(struct net_buf_simple, size) == 6 &&
               offsetof(struct net_buf_simple, storage) == 8 &&
               sizeof(struct net_buf_simple) == 12,
               "Unexpected net_buf_simple layout");

struct k_work;

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern int bt_mesh_ext_client_send_msg(void *, struct net_buf_simple *, bool,
                                       void (*)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * Retain these definitions from the pinned object and make them visible to
 * this translation unit at link time. The excerpt does not contain the
 * callback body or the log strings. Replace only the original
 * bt_mesh_rpr_link_close definition.
 */
extern void w60_rpr_cli_timeout_handler(struct k_work *);

int bt_mesh_rpr_link_close(void *params, uint8_t reason)
{
    _Alignas(4) uint8_t storage[7];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .storage = storage,
    };

    if (params == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if ((reason & 0xfdU) != 0U) {
        bt_mesh_lib_log_error("Invalid Link Close Reason 0x%02x", reason);
        return -22;
    }

    bt_mesh_ext_model_msg_init(&msg, 0x805aU);
    bt_mesh_ext_buf_simple_add_u8(&msg, reason);
    return bt_mesh_ext_client_send_msg(params, &msg, true, w60_rpr_cli_timeout_handler);
}
