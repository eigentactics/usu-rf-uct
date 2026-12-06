/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct k_work;

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg,
                                       uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *msg,
                                            uint16_t value);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *msg,
                                             uint8_t value);
extern int bt_mesh_ext_client_send_msg(void *param, struct net_buf_simple *msg,
                                      bool need_ack,
                                      void (*on_timeout)(struct k_work *));

/* The original timeout callback must be made visible to the linker. */
extern void w60_prb_cli_timeout_handler(struct k_work *work);

extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_private_node_identity_set(void *param, uint16_t net_idx,
                                      uint8_t identity)
{
    if (param == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }
    if (net_idx >= 0x1000u) {
        bt_mesh_lib_log_error("Invalid MPB NetKeyIndex 0x%04x", net_idx);
        return -22;
    }
    if (identity > 1u) {
        bt_mesh_lib_log_error("Invalid private_node_id 0x%02x", identity);
        return -22;
    }

    _Alignas(8) uint8_t storage[9];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof storage,
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x8067u);
    bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
    bt_mesh_ext_buf_simple_add_u8(&msg, identity);
    return bt_mesh_ext_client_send_msg(param, &msg, true, w60_prb_cli_timeout_handler);
}
