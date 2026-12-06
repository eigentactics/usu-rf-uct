/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_uar_valid(void *uar);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_be16(void *buf, uint16_t val);
extern void bt_mesh_add_uar_be(void *buf, void *uar);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *ctx, uint8_t cred);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint8_t tag);
extern void bt_mesh_ext_net_tx_set_sub(void *tx, void *sub);
extern void bt_mesh_ext_net_tx_set_ctx(void *tx, void *ctx);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern void bt_mesh_ext_net_tx_set_src(void *tx, uint16_t src);
extern uint8_t bt_mesh_direct_ctl_net_transmit_get(void);
extern void bt_mesh_ext_net_tx_set_xmit(void *tx, uint8_t xmit);
extern int bt_mesh_ext_ctl_send(void *tx, uint8_t ctl_op, void *data, uint16_t len, void *cb, void *cb_data);
extern const uint8_t dep_node_update_send_cb[];

struct simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

int send_dep_node_update(void *sub, void *param)
{
    uint8_t data[8];
    struct simple_buf buf = { data, 0, 6, data };

    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint8_t *p = (uint8_t *)param;
    if (*(int16_t *)(p + 2) <= 0) {
        bt_mesh_lib_log_error("Invalid dependent node update");
        return -22;
    }

    if (!bt_mesh_uar_valid(p + 4)) {
        bt_mesh_lib_log_error("Invalid dependent node unicast address range (0x%04x, %d)", *(uint16_t *)(p + 4) >> 1, p[6]);
        return -22;
    }

    uint8_t type = (uint8_t)((*(uint16_t *)p & 1u) << 7);
    bt_mesh_ext_buf_simple_add_u8(&buf, type);
    bt_mesh_ext_buf_simple_add_be16(&buf, *(uint16_t *)(p + 2));
    bt_mesh_add_uar_be(&buf, p + 4);

    uint8_t *cfg = (uint8_t *)bt_mesh_ext_config_get();
    void *ctx = bt_mesh_ext_calloc(cfg[42]);
    if (!ctx) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    cfg = (uint8_t *)bt_mesh_ext_config_get();
    void *tx = bt_mesh_ext_calloc(cfg[38]);
    if (!tx) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(ctx);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xffff);
    bt_mesh_ext_msg_ctx_set_addr(ctx, 0xfffb);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 2);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 2);
    bt_mesh_ext_net_tx_set_sub(tx, sub);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    int ret = bt_mesh_ext_ctl_send(tx, 16, buf.data, buf.len, (void *)dep_node_update_send_cb, sub);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return ret;
}
