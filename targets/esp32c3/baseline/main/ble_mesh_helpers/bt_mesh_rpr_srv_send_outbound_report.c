/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

extern void *find_rpr_srv_with_condition(const void *cond, void *pred);
extern bool find_rpr_srv_with_condition_uuid(const void *srv, const void *uuid);
extern void *bt_mesh_ext_alloc_buf(size_t size);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_ext_model_msg_init(void *buf, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t val);
extern int cache_rpr_report(void *srv, void *buf, uint32_t outbound);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint32_t tag);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *buf, const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

struct bt_mesh_send_cb_s {
    void (*start)(uint16_t, int, void *);
    void (*end)(int, void *);
};
extern const struct bt_mesh_send_cb_s rpr_pdu_report_cb;
extern const char *bt_hex(const void *buf, size_t len);

/* rpr.c.o inlines bt_mesh_nppi_2_str (.LC44-.LC47). */
static const char *rpr_nppi_str(uint8_t nppi)
{
    switch (nppi) {
    case 0: return "DevKey Refresh";
    case 1: return "Node Addr Refresh";
    case 2: return "Node Comp Refresh";
    default: return "Unknown NPPI";
    }
}

/* rpr.c.o inlines bt_mesh_rpr_state_2_str (.LC29-.LC33, .LC38). */
static const char *rpr_state_str(uint8_t state)
{
    switch (state) {
    case 0: return "Idle";
    case 1: return "Opening";
    case 2: return "Active";
    case 3: return "Outbound Packet Transfer";
    case 4: return "Closing";
    default: return "Unknown state";
    }
}

int bt_mesh_rpr_srv_send_outbound_report(void *cond, uint32_t use_uuid)
{
    if (cond == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint8_t *srv;
    if (use_uuid != 0) {
        srv = (uint8_t *)find_rpr_srv_with_condition(cond, (void *)find_rpr_srv_with_condition_uuid);
        if (srv == NULL) {
            bt_mesh_lib_log_error("Remote Provisioning Server not exists");
            return -19;
        }
    } else {
        srv = (uint8_t *)cond;
    }

    uint8_t state = *(srv + 64);
    if ((uint8_t)(state - 2) > 1) {
        bt_mesh_lib_log_error("Invalid state 0x%02x for sending RP Outbound Report", state);
        return -22;
    }

    void *buf = bt_mesh_ext_alloc_buf(11);
    if (buf == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    if (*(srv + 64) == 3) {
        *(srv + 64) = 2;
        *(srv + 81) = (uint8_t)(*(srv + 81) + 1);
    }

    bt_mesh_ext_model_msg_init(buf, 0x805e);
    bt_mesh_ext_buf_simple_add_u8(buf, *(srv + 81));

    if (*(srv + 111) & 1U) {
        bt_mesh_lib_log_warn("RprOb:%d:LnkBsy:Cache", (*(const uint32_t *)(srv + 108) >> 25) & 1U);
        return cache_rpr_report(srv, buf, 1);
    }

    bt_mesh_lib_log_info("Send Outbound Report, number %d, state: %s, nppi: %s", *(srv + 81), rpr_state_str(*(srv + 64)), rpr_nppi_str(*(srv + 94)));
    const uint8_t *cfg = bt_mesh_ext_config_get();
    void *ctx = bt_mesh_ext_calloc(*(cfg + 42));
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free_buf(buf);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xfffe);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0xff);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 1);
    bt_mesh_ext_msg_ctx_set_net_idx(ctx, *(const uint16_t *)(srv + 90));
    bt_mesh_ext_msg_ctx_set_addr(ctx, *(const uint16_t *)(srv + 92));

    int err = bt_mesh_ext_model_send(*(void * const *)srv, ctx, buf, &rpr_pdu_report_cb, srv);
    if (err == 0) {
        *(srv + 111) |= 3U;
    } else {
        bt_mesh_lib_log_warn("RprSrvSnd:%s:Fail:%d", bt_hex(*(void **)buf, *(uint16_t *)((uint8_t *)buf + 4)), err);
    }

    bt_mesh_ext_free_buf(ctx);
    bt_mesh_ext_free_buf(buf);
    return err;
}
