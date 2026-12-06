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

void path_metric_act(void *model, void *ctx, void *buf, uint32_t op)
{
    uint8_t msg_buf[10];
    struct net_buf_simple msg = {
        .data = msg_buf,
        .len = 0,
        .size = sizeof(msg_buf),
        .__buf = msg_buf,
    };
    uint16_t net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint8_t val = 0;
    void *sub;

    if (net_idx >= 0x1000U) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return;
    }

    if (op == 0x807fU) {
        val = bt_mesh_ext_buf_simple_pull_u8(buf);
        if ((val & 7U) != 0U) {
            bt_mesh_lib_log_error("RFU path metric type");
            return;
        }
        if ((uint8_t)(val >> 5) != 0U) {
            bt_mesh_lib_log_error("Prohibited field");
            return;
        }
        bt_mesh_ext_model_msg_init(&msg, 0x8080U);
        sub = bt_mesh_ext_subnet_get(net_idx);
        if (sub != NULL) {
            void (*fn440)(void *, uint8_t);
            void (*fn448)(void *, uint8_t);

            memcpy(&fn440, bt_mesh_ext_funcs_get() + 440, sizeof(fn440));
            fn440(sub, 0U);

            memcpy(&fn448, bt_mesh_ext_funcs_get() + 448, sizeof(fn448));
            fn448(sub, (uint8_t)(val >> 3));
        }
    } else {
        bt_mesh_ext_model_msg_init(&msg, 0x8080U);
        sub = bt_mesh_ext_subnet_get(net_idx);
    }

    if (sub == NULL) {
        bt_mesh_ext_buf_simple_add_u8(&msg, 4U);
        bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
        bt_mesh_ext_buf_simple_add_u8(&msg, val);
    } else {
        uint8_t (*fn444)(void *);
        uint8_t (*fn436)(void *);
        uint8_t type;
        uint8_t unit;

        bt_mesh_ext_buf_simple_add_u8(&msg, 0U);
        bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);

        memcpy(&fn444, bt_mesh_ext_funcs_get() + 444, sizeof(fn444));
        type = fn444(sub);

        memcpy(&fn436, bt_mesh_ext_funcs_get() + 436, sizeof(fn436));
        unit = fn436(sub);

        bt_mesh_ext_buf_simple_add_u8(&msg, (uint8_t)((type << 3) | unit));
    }

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Path Metric Status");
    }
}
