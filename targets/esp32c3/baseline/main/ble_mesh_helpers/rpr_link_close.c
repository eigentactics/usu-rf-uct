/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern const char *bt_mesh_rpr_state_2_str(uint8_t state);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern uint16_t bt_mesh_ext_msg_ctx_get_net_idx(void *ctx);
extern uint32_t bt_mesh_ext_timer_remaining_get(void *timer);
extern void bt_mesh_ext_timer_cancel(void *timer);
extern void bt_mesh_rpr_srv_recv_link_close(void *model, void *ctx, uint8_t reason);
extern void send_rpr_srv_link_status(void *model, void *ctx, uint8_t status);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_warn(const char *fmt, ...);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

void rpr_link_close(void *model, void *ctx, void *buf)
{
    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    uint8_t reason = bt_mesh_ext_buf_simple_pull_u8(buf);
    if ((reason & 253) != 0) {
        bt_mesh_lib_log_error("Invalid Link Close reason 0x%02x", reason);
        return;
    }

    bt_mesh_lib_log_info("Link Close, state: %s, reason 0x%02x", bt_mesh_rpr_state_2_str(srv[64]), reason);

    uint8_t state = srv[64];
    if (state == 0) {
        send_rpr_srv_link_status(model, ctx, 0);
        return;
    }

    if ((uint8_t)(state - 1) <= 2) {
        uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
        uint16_t net_idx = bt_mesh_ext_msg_ctx_get_net_idx(ctx);
        if (addr != *(uint16_t *)(srv + 92)) {
            bt_mesh_lib_log_warn("InvAdr:%04x:%04x", *(uint16_t *)(srv + 92), addr);
            send_rpr_srv_link_status(model, ctx, 2);
            return;
        }
        if (net_idx != *(uint16_t *)(srv + 90)) {
            bt_mesh_lib_log_warn("InvNetID:%d:%d", *(uint16_t *)(srv + 90), net_idx);
            send_rpr_srv_link_status(model, ctx, 2);
            return;
        }
    }

    if (bt_mesh_ext_timer_remaining_get(*(void **)(srv + 120)) != 0) {
        bt_mesh_ext_timer_cancel(*(void **)(srv + 120));
    }

    bt_mesh_rpr_srv_recv_link_close(model, ctx, reason);
}
