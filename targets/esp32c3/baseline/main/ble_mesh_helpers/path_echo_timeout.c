/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern uint16_t bt_mesh_ext_primary_addr(void);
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
extern void bt_mesh_ext_net_tx_set_src(void *tx, uint16_t src);
extern uint8_t bt_mesh_direct_ctl_net_transmit_get(void);
extern void bt_mesh_ext_net_tx_set_xmit(void *tx, uint8_t xmit);
extern int bt_mesh_ext_ctl_send(void *tx, uint8_t ctl_op, void *data, uint16_t len, void *cb, void *cb_data);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));
extern const uint8_t path_echo_req_send_cb[];

void path_echo_timeout(void *timer)
{
    bt_mesh_lib_log_info("Path Echo timer expired");
    uint8_t *fwd = (uint8_t *)bt_mesh_ext_timer_get_user_data(timer);
    if (!fwd) {
        __assert_func("", 1764, "", "");
    }

    if (*(uint16_t *)(fwd + 24) != bt_mesh_ext_primary_addr()) {
        return;
    }

    if (!*(void **)(fwd + 4)) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "send_path_echo_req");
        bt_mesh_lib_log_error("Failed to send Path Echo Request");
        return;
    }

    uint8_t *cfg = (uint8_t *)bt_mesh_ext_config_get();
    void *ctx = bt_mesh_ext_calloc(cfg[42]);
    if (!ctx) {
        bt_mesh_lib_log_error("%s, Out of memory", "send_path_echo_req");
        bt_mesh_lib_log_error("Failed to send Path Echo Request");
        return;
    }

    cfg = (uint8_t *)bt_mesh_ext_config_get();
    void *tx = bt_mesh_ext_calloc(cfg[38]);
    if (!tx) {
        bt_mesh_lib_log_error("%s, Out of memory", "send_path_echo_req");
        bt_mesh_ext_free(ctx);
        bt_mesh_lib_log_error("Failed to send Path Echo Request");
        return;
    }

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xffff);
    bt_mesh_ext_msg_ctx_set_addr(ctx, *(uint16_t *)(fwd + 36));
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 127);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 2);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 2);
    bt_mesh_ext_net_tx_set_sub(tx, *(void **)(fwd + 4));
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    int err = bt_mesh_ext_ctl_send(tx, 14, NULL, 0, (void *)path_echo_req_send_cb, fwd);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    if (err) {
        bt_mesh_lib_log_error("Failed to send Path Echo Request");
    }
}
