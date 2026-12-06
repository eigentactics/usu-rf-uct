/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *df_srv;

extern void bt_mesh_ext_model_msg_init(void *msg, uint32_t opcode);
extern uint32_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void bt_mesh_ext_buf_simple_add_u8(void *msg, uint32_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *msg, void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

void directed_ctl_relay_retransmit_act(void *model, void *ctx, void *buf, uint32_t op)
{
    uint8_t msg_data[7];
    struct net_buf_simple msg = { msg_data, 0, 7, msg_data };

    if (df_srv == 0) {
        bt_mesh_lib_log_error("No Directed Forwarding Server context provided");
        return;
    }

    bt_mesh_ext_model_msg_init(&msg, 0x80b0);
    if (op == 0x80af) {
        df_srv[22] = (uint8_t)bt_mesh_ext_buf_simple_pull_u8(buf);
        bt_mesh_lib_log_info("UpdDfsDirctCtlRlyTmit:%04x", df_srv[21]);
    }
    bt_mesh_ext_buf_simple_add_u8(&msg, df_srv[22]);

    if (bt_mesh_ext_model_send(model, ctx, &msg, 0, 0) != 0) {
        bt_mesh_lib_log_error("Failed to send Directed Control Relay Retransmit Status");
    }
}
