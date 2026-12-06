/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_client_common_param;
struct k_work;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(sizeof(void *) == 4, "ILP32 required");
_Static_assert(offsetof(struct net_buf_simple, data) == 0, "data offset");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "backing buffer offset");
_Static_assert(sizeof(struct net_buf_simple) == 12, "buffer descriptor size");

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                       uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *msg,
                                            uint16_t value);
extern int bt_mesh_ext_client_send_msg(
    struct bt_mesh_client_common_param *common,
    struct net_buf_simple *msg,
    bool need_ack,
    void (*handler)(struct k_work *));

/* If this symbol is object-local, expose the original handler when linking. */
extern void w60_prb_cli_timeout_handler(struct k_work *work);

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_private_node_identity_get(
    struct bt_mesh_client_common_param *common, uint16_t net_idx)
{
    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }
    if (net_idx >= 0x1000u) {
        bt_mesh_lib_log_error("Invalid MPB NetKeyIndex 0x%04x", net_idx);
        return -22;
    }

    _Alignas(4) uint8_t storage[8];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x8066u);
    bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_prb_cli_timeout_handler);
}
