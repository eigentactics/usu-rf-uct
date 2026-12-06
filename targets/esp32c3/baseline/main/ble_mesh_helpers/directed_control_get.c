/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void bt_mesh_ext_model_msg_init(void *msg, uint32_t opcode);
extern void *bt_mesh_ext_subnet_get(uint32_t net_idx);
extern void bt_mesh_ext_buf_simple_add_u8(void *msg, uint32_t val);
extern void bt_mesh_ext_buf_simple_add_le16(void *msg, uint32_t val);
extern void bt_mesh_ext_buf_simple_add_mem(void *msg, const void *mem, uint32_t len);
extern void **bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *msg, void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

void directed_control_get(void *model, void *ctx, void *buf)
{
    uint8_t msg_data[14];
    struct net_buf_simple msg = { msg_data, 0, 14, msg_data };
    uint32_t net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    void *sub;

    if (net_idx >= 0x1000U) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return;
    }

    bt_mesh_ext_model_msg_init(&msg, 0x807d);
    sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == 0) {
        uint8_t zeros[5] = { 0, 0, 0, 0, 0 };
        bt_mesh_ext_buf_simple_add_u8(&msg, 4);
        bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
        bt_mesh_ext_buf_simple_add_mem(&msg, zeros, 5);
    } else {
        bt_mesh_ext_buf_simple_add_u8(&msg, 0);
        bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
        bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[360 / 4])(sub));
        bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[368 / 4])(sub));
        bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[376 / 4])(sub));
        bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[384 / 4])(sub));
        bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[392 / 4])(sub));
    }

    if (bt_mesh_ext_model_send(model, ctx, &msg, 0, 0) != 0) {
        bt_mesh_lib_log_error("Failed to send Directed Control Status");
    }
}
