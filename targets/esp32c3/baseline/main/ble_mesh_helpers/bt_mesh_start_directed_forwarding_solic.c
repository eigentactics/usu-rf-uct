/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t path_req_solic_send_cb[];

extern void *bt_mesh_ext_alloc_buf(uint32_t size);
extern void bt_mesh_ext_buf_simple_add_be16(void *buf, uint16_t val);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint32_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint32_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint32_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *ctx, uint32_t cred);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint32_t tag);
extern void bt_mesh_ext_net_tx_set_sub(void *tx, void *sub);
extern void bt_mesh_ext_net_tx_set_ctx(void *tx, void *ctx);
extern void bt_mesh_ext_net_tx_set_src(void *tx, uint32_t src);
extern void bt_mesh_ext_net_tx_set_xmit(void *tx, uint32_t xmit);
extern uint32_t bt_mesh_ext_primary_addr(void);
extern uint32_t bt_mesh_direct_ctl_net_transmit_get(void);
extern int bt_mesh_ext_ctl_send(void *tx, uint32_t ctl_op, void *data, uint16_t len, const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

int bt_mesh_start_directed_forwarding_solic(void *sub, uint16_t *addrs, uint32_t count)
{
    if (!sub || !addrs || count == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    for (uint32_t i = 0; i < count; i++) {
        uint16_t addr = addrs[i];
        if ((uint16_t)(addr - 1U) >= 0xfffdU || addr == 0xfffbU) {
            bt_mesh_lib_log_error("Invalid addr 0x%04x for solicitation", addr);
            return -22;
        }
    }

    uint32_t cnt_u8 = (uint8_t)count;
    if (cnt_u8 == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "send_path_req_solic");
        bt_mesh_lib_log_error("Failed to send Path Request Solicitation");
        return -22;
    }

    uint8_t *buf = (uint8_t *)bt_mesh_ext_alloc_buf(cnt_u8 * 2U);
    if (!buf) {
        bt_mesh_lib_log_error("%s, Out of memory", "send_path_req_solic");
        bt_mesh_lib_log_error("Failed to send Path Request Solicitation");
        return -12;
    }

    for (uint32_t i = 0; i < cnt_u8; i++) {
        bt_mesh_ext_buf_simple_add_be16(buf, addrs[i]);
    }

    void *ctx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[42]);
    if (!ctx) {
        bt_mesh_lib_log_error("%s, Out of memory", "send_path_req_solic");
        bt_mesh_ext_free(buf);
        bt_mesh_lib_log_error("Failed to send Path Request Solicitation");
        return -12;
    }

    void *tx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[38]);
    if (!tx) {
        bt_mesh_lib_log_error("%s, Out of memory", "send_path_req_solic");
        bt_mesh_ext_free(buf);
        bt_mesh_ext_free(ctx);
        bt_mesh_lib_log_error("Failed to send Path Request Solicitation");
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xffffU);
    bt_mesh_ext_msg_ctx_set_addr(ctx, 0xfffbU);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 127U);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 2U);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 2U);
    bt_mesh_ext_net_tx_set_sub(tx, sub);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    int err = bt_mesh_ext_ctl_send(tx, 17U, *(void **)buf, *(uint16_t *)(buf + 4), path_req_solic_send_cb, sub);
    bt_mesh_ext_free_buf(buf);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free_buf(tx);

    if (err != 0) {
        bt_mesh_lib_log_error("Failed to send Path Request Solicitation");
    }
    return err;
}
