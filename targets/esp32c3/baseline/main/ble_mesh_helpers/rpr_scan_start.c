/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct rpr_scan_start_evt {
    void *model;
    uint8_t items_limit;
    uint8_t timeout;
    uint8_t uuid[16];
    uint16_t net_idx;
    uint16_t addr;
    uint8_t pad[10];
};

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void *bt_mesh_ext_buf_simple_pull_mem(void *buf, uint32_t len);
extern uint16_t bt_mesh_ext_msg_ctx_get_net_idx(void *ctx);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern void reset_rpr_scan_state(void *srv);
extern void bt_mesh_ext_timer_submit(void *timer, uint32_t ms);
extern uint32_t bt_mesh_ext_timer_get_32(void);
extern void send_rpr_scan_status(void *model, void *ctx, uint8_t status);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_funcs_get(void);
extern const char *bt_hex(const void *buf, size_t len);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_warn(const char *fmt, ...);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

void rpr_scan_start(void *model, void *ctx, void *buf)
{
    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    uint16_t len = *(uint16_t *)((uint8_t *)buf + 4);
    if ((len & (uint16_t)~16U) != 2) {
        bt_mesh_lib_log_error("Invalid Remote Provisioning Scan Start (len %d)", len);
        return;
    }

    uint8_t items_limit = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (items_limit > srv[12]) {
        bt_mesh_lib_log_error("Too large Scan Items Limit 0x%02x", items_limit);
        send_rpr_scan_status(model, ctx, 1);
        return;
    }

    uint8_t timeout = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (timeout == 0) {
        bt_mesh_lib_log_error("Prohibited Scan Timeout 0x%02x", 0);
        return;
    }

    uint16_t net_idx = bt_mesh_ext_msg_ctx_get_net_idx(ctx);
    uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);

    uint8_t state = srv[16];
    if ((uint8_t)(state - 1) <= 1) {
        if (*(uint16_t *)(srv + 28) != addr || *(uint16_t *)(srv + 30) != net_idx) {
            bt_mesh_lib_log_warn("Invalid scan state, src 0x%04x, net_idx 0x%04x", addr, net_idx);
            send_rpr_scan_status(model, ctx, 2);
            return;
        }
        reset_rpr_scan_state(srv);
    } else if (state != 0) {
        reset_rpr_scan_state(srv);
    }

    if (*(uint16_t *)((uint8_t *)buf + 4) == 0) {
        bt_mesh_lib_log_info("Multiple device scan");
        srv[16] = 1;
    } else {
        bt_mesh_lib_log_info("Single device scan, uuid %s", bt_hex(*(void **)buf, *(uint16_t *)((uint8_t *)buf + 4)));
        void *uuid = bt_mesh_ext_buf_simple_pull_mem(buf, 16);
        memcpy(srv + 32, uuid, 16);
        srv[16] = 2;
    }

    if (items_limit == 0) {
        items_limit = srv[12];
    }

    srv[19] = ((uint8_t)(srv[64] - 1) < 2) ? 1 : 0;
    srv[17] = items_limit;
    srv[18] = timeout;
    *(uint16_t *)(srv + 28) = addr;
    *(uint16_t *)(srv + 30) = net_idx;

    bt_mesh_ext_timer_submit(*(void **)(srv + 24), 500);
    *(uint32_t *)(srv + 20) = bt_mesh_ext_timer_get_32();
    send_rpr_scan_status(model, ctx, 0);

    if ((*(const uint32_t *)bt_mesh_ext_config_get()) & 2U) {
        typedef void (*fn280_t)(int, int, int);
        (*(fn280_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 280))(0, 2, 0);
        (*(fn280_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 280))(0, 3, 0);
    }

    struct rpr_scan_start_evt evt;
    volatile uint16_t *z16 = (volatile uint16_t *)evt.pad;
    for (int i = 0; i < 5; i++) {
        z16[i] = 0;
    }
    evt.model = *(void **)srv;
    evt.items_limit = srv[17];
    evt.timeout = srv[18];
    evt.net_idx = *(uint16_t *)(srv + 30);
    evt.addr = *(uint16_t *)(srv + 28);
    memcpy(evt.uuid, srv + 32, 16);

    bt_mesh_lib_log_info("RprScnForUidStr:%s", bt_hex(srv + 32, 16));
    typedef void (*evt_cb_t)(uint8_t, const void *, uint32_t);
    evt_cb_t cb = *(evt_cb_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 724);
    uint8_t evt_id = *((const uint8_t *)bt_mesh_ext_config_get() + 127);
    cb(evt_id, &evt, 36);
}
