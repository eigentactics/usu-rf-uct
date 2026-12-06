/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg,
                                  const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

void discovery_table_caps_set(void *model, void *ctx, void *buf)
{
    uint8_t msg_buf[11];
    struct net_buf_simple msg = {
        .data = msg_buf,
        .len = 0,
        .size = sizeof(msg_buf),
        .__buf = msg_buf,
    };
    uint16_t net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint8_t max_entries;
    void *sub;

    if (net_idx >= 0x1000U) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return;
    }

    max_entries = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (max_entries == 0U) {
        bt_mesh_lib_log_error("Invalid max concurrent init value");
        return;
    }

    bt_mesh_ext_model_msg_init(&msg, 0x8083U);
    sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == NULL) {
        bt_mesh_ext_buf_simple_add_u8(&msg, 4U);
        bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
        bt_mesh_ext_buf_simple_add_u8(&msg, max_entries);
        bt_mesh_ext_buf_simple_add_u8(&msg, 0U);
    } else {
        uint8_t (*fn468)(void *);
        uint8_t (*fn480)(void *, uint8_t);

        memcpy(&fn468, bt_mesh_ext_funcs_get() + 468, sizeof(fn468));
        if (fn468(sub) < max_entries) {
            bt_mesh_ext_buf_simple_add_u8(&msg, 15U);
        } else {
            memcpy(&fn480, bt_mesh_ext_funcs_get() + 480, sizeof(fn480));
            fn480(sub, max_entries);
            bt_mesh_ext_buf_simple_add_u8(&msg, 0U);
        }

        bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
        bt_mesh_ext_buf_simple_add_u8(&msg, max_entries);

        memcpy(&fn468, bt_mesh_ext_funcs_get() + 468, sizeof(fn468));
        bt_mesh_ext_buf_simple_add_u8(&msg, fn468(sub));
    }

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Discovery Table Capabilities Status");
    }
}
