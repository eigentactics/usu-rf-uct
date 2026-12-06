/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *df_srv;

extern void bt_mesh_ext_model_msg_init(void *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(void *msg, uint32_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *msg, void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

void directed_paths_get(void *model, void *ctx, void *buf)
{
    uint8_t msg_data[14];
    struct net_buf_simple msg = { msg_data, 0, 14, msg_data };
    (void)buf;

    if (df_srv == 0) {
        bt_mesh_lib_log_error("No Directed Forwarding Server context provided");
        return;
    }

    bt_mesh_ext_model_msg_init(&msg, 0x80a3);
    bt_mesh_ext_buf_simple_add_le16(&msg, *(const alias_u16 *)(df_srv + 8));
    bt_mesh_ext_buf_simple_add_le16(&msg, *(const alias_u16 *)(df_srv + 10));
    bt_mesh_ext_buf_simple_add_le16(&msg, *(const alias_u16 *)(df_srv + 12));
    bt_mesh_ext_buf_simple_add_le16(&msg, *(const alias_u16 *)(df_srv + 14));

    if (bt_mesh_ext_model_send(model, ctx, &msg, 0, 0) != 0) {
        bt_mesh_lib_log_error("Failed to send Directed Paths Status");
    }
}
