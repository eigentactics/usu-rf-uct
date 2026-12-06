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

extern uint8_t *df_srv;

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg,
                                  const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static void store_u16(uint8_t *p, uint16_t v)
{
    memcpy(p, &v, sizeof(v));
}

void path_discovery_timing_ctl_act(void *model, void *ctx, void *buf, uint32_t op)
{
    uint8_t msg_buf[11];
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

    if (op == 0x80a8U) {
        uint16_t mon_int = bt_mesh_ext_buf_simple_pull_le16(buf);
        uint16_t retry_int = bt_mesh_ext_buf_simple_pull_le16(buf);
        uint8_t disc_int = bt_mesh_ext_buf_simple_pull_u8(buf);

        if ((uint8_t)(disc_int >> 2) != 0U) {
            bt_mesh_lib_log_error("Prohibited field");
            return;
        }

        store_u16(df_srv + 16, mon_int);
        store_u16(df_srv + 18, retry_int);
        df_srv[20] = (uint8_t)((df_srv[20] & ~3U) | (disc_int & 3U));
    }

    bt_mesh_ext_model_msg_init(&msg, 0x80a9U);
    bt_mesh_ext_buf_simple_add_le16(&msg, load_u16(df_srv + 16));
    bt_mesh_ext_buf_simple_add_le16(&msg, load_u16(df_srv + 18));
    bt_mesh_ext_buf_simple_add_u8(&msg, df_srv[20] & 3U);

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Path Discovery Timing Control Status");
    }
}
