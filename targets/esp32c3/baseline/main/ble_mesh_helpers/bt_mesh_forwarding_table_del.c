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
    uint8_t *__buf;
};

struct bt_mesh_forwarding_table_del {
    uint16_t net_idx;
    uint16_t path_origin;
    uint16_t dst;
};

_Static_assert(offsetof(struct bt_mesh_forwarding_table_del, net_idx) == 0 &&
               offsetof(struct bt_mesh_forwarding_table_del, path_origin) == 2 &&
               offsetof(struct bt_mesh_forwarding_table_del, dst) == 4,
               "RV32 bt_mesh_forwarding_table_del layout");

struct k_work;

extern uint32_t bt_mesh_ext_client_common_get_opcode(const void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_forwarding_table_del(void *common, const struct bt_mesh_forwarding_table_del *del)
{
    if (common == NULL || del == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (del->net_idx > 0x0fffu) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", del->net_idx);
        return -22;
    }

    if ((int16_t)del->path_origin <= 0) {
        bt_mesh_lib_log_error("Invalid Path Origin 0x%04x", del->path_origin);
        return -22;
    }

    if (del->dst == 0u || del->dst == 0xfffbu) {
        bt_mesh_lib_log_error("Invalid Destination 0x%04x", del->dst);
        return -22;
    }

    if (del->path_origin == del->dst) {
        bt_mesh_lib_log_error("Path Origin equals to Destination (addr 0x%04x)", del->path_origin);
        return -22;
    }

    _Alignas(4) uint8_t storage[12];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_le16(&msg, del->net_idx);
    bt_mesh_ext_buf_simple_add_le16(&msg, del->path_origin);
    bt_mesh_ext_buf_simple_add_le16(&msg, del->dst);

    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}
