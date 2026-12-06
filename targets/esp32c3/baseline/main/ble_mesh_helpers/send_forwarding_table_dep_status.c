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

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg,
                                  const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void send_forwarding_table_dep_status(void *model, void *ctx,
                                      uint8_t status, uint16_t net_idx,
                                      uint16_t path_origin, uint16_t dst)
{
    uint8_t msg_buf[13];
    struct net_buf_simple msg = {
        .data = msg_buf,
        .len = 0,
        .size = sizeof(msg_buf),
        .__buf = msg_buf,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x8089U);
    bt_mesh_ext_buf_simple_add_u8(&msg, status);
    bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
    bt_mesh_ext_buf_simple_add_le16(&msg, path_origin);
    bt_mesh_ext_buf_simple_add_le16(&msg, dst);

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Forwarding Table Dependents Status");
    }
}
