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

extern uint8_t *df_srv;

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg,
                                  const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

void rssi_threshold_act(void *model, void *ctx, void *buf, uint32_t op)
{
    uint8_t msg_buf[8];
    struct net_buf_simple msg = {
        .data = msg_buf,
        .len = 0,
        .size = sizeof(msg_buf),
        .__buf = msg_buf,
    };

    if (df_srv == NULL) {
        bt_mesh_lib_log_error("No Directed Forwarding Server context provided");
        return;
    }

    bt_mesh_ext_model_msg_init(&msg, 0x80a1U);

    if (op == 0x80a0U) {
        uint8_t margin = bt_mesh_ext_buf_simple_pull_u8(buf);
        if (margin > 50U) {
            bt_mesh_lib_log_error("Invalid rssi margin 0x%02x", margin);
            return;
        }
        df_srv[7] = margin;
        bt_mesh_lib_log_info("UpdDfsDirctRssiMg:%04x", margin);
    }

    bt_mesh_ext_buf_simple_add_u8(&msg, df_srv[6]);
    bt_mesh_ext_buf_simple_add_u8(&msg, df_srv[7]);

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Rssi Threshold Status");
    }
}
