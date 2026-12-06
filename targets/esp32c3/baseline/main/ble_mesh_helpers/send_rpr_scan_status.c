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

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg, const void *cb, void *cb_data);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

void send_rpr_scan_status(void *model, void *ctx, uint8_t status)
{
    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    uint8_t msg_data[10];
    struct net_buf_simple msg = {
        .data = msg_data,
        .len = 0,
        .size = 10,
        .__buf = msg_data,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x8054);
    bt_mesh_ext_buf_simple_add_u8(&msg, status);
    bt_mesh_ext_buf_simple_add_u8(&msg, srv[16]);
    bt_mesh_ext_buf_simple_add_u8(&msg, srv[17]);
    bt_mesh_ext_buf_simple_add_u8(&msg, srv[18]);

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Remote Provisioning Scan Status");
    }
}
