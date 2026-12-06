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

extern uint32_t bt_mesh_ext_client_common_get_opcode(void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *msg, uint16_t val);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *msg, uint8_t val);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*timeout_cb)(void *));
extern void w60_df_cli_timeout_handler(void *work);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_wanted_lanes_set(void *common, uint16_t net_idx, uint8_t wanted_lanes)
{
    _Alignas(4) uint8_t storage[9];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (net_idx >= 0x1000u) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return -22;
    }

    if (wanted_lanes == 0u) {
        bt_mesh_lib_log_error("Prohibited wanted lanes 0x%02x", 0);
        return -22;
    }

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
    bt_mesh_ext_buf_simple_add_u8(&msg, wanted_lanes);
    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}
