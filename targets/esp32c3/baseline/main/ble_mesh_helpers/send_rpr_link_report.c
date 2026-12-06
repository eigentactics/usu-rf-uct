/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_ext_model_msg_init(void *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(void *msg, uint32_t val);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint32_t tag);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *msg, const void *cb, void *cb_data);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

struct net_buf_simple_s {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct bt_mesh_send_cb_s {
    void (*start)(uint16_t, int, void *);
    void (*end)(int, void *);
};
extern const struct bt_mesh_send_cb_s rpr_link_report_cb;

int send_rpr_link_report(void *srv_arg, uint32_t status)
{
    uint8_t *srv = (uint8_t *)srv_arg;
    uint8_t msg_data[9];
    struct net_buf_simple_s msg = {
        .data = msg_data,
        .len = 0,
        .size = 9,
        .__buf = msg_data,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x805c);
    bt_mesh_ext_buf_simple_add_u8(&msg, status);
    bt_mesh_ext_buf_simple_add_u8(&msg, *(srv + 64));

    if ((uint8_t)(status - 6U) <= 1U) {
        bt_mesh_ext_buf_simple_add_u8(&msg, *(srv + 109));
    }

    const uint8_t *cfg = bt_mesh_ext_config_get();
    void *ctx = bt_mesh_ext_calloc(*(cfg + 42));
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_net_idx(ctx, *(const uint16_t *)(srv + 90));
    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xfffe);
    bt_mesh_ext_msg_ctx_set_addr(ctx, *(const uint16_t *)(srv + 92));
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0xff);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 1);

    int err = bt_mesh_ext_model_send(*(void * const *)srv, ctx, &msg, &rpr_link_report_cb, srv);
    bt_mesh_ext_free(ctx);
    return err;
}
