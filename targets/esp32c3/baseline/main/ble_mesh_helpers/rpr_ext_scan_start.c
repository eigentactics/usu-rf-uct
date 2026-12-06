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

struct rpr_ext_scan_start_evt {
    void *model;
    uint8_t ad_count;
    uint8_t pad0[3];
    void *ad_types;
    uint8_t uuid[16];
    uint8_t timeout;
    uint8_t index;
    uint16_t net_idx;
    uint16_t addr;
    uint8_t pad1[2];
};

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void *bt_mesh_ext_buf_simple_pull_mem(void *buf, uint32_t len);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_funcs_get(void);
extern uint8_t bt_mesh_ext_msg_ctx_get_send_tag(void *ctx);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint8_t tag);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *buf, const void *data, uint32_t len);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg, const void *cb, void *cb_data);
extern void send_rpr_ext_scan_report(void *model, void *ctx, uint8_t status,
                                     const uint8_t *uuid, uint32_t a4,
                                     uint32_t a5, void *ext_scan);
extern int bt_mesh_timer_alloc(void *timer_ptr, void (*cb)(void *));
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern uint16_t bt_mesh_ext_msg_ctx_get_net_idx(void *ctx);
extern void bt_mesh_ext_timer_submit(void *timer, uint32_t ms);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern const char *bt_hex(const void *buf, size_t len);
extern void rpr_ext_scan_timeout(void *work);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

void rpr_ext_scan_start(void *model, void *ctx, void *buf)
{
    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    uint8_t ad_cnt = bt_mesh_ext_buf_simple_pull_u8(buf);
    if ((uint8_t)(ad_cnt - 1) > 15) {
        bt_mesh_lib_log_error("Invalid AD Type Filter Count %d", ad_cnt);
        return;
    }

    uint16_t rem = *(uint16_t *)((uint8_t *)buf + 4);
    if (rem != ad_cnt && rem != (uint8_t)(ad_cnt + 17)) {
        bt_mesh_lib_log_error("Invalid Remote Provisioning Extended Scan Start (len %d)", rem);
        return;
    }

    const uint8_t *ad_types = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, ad_cnt);
    for (uint32_t i = 0; i < ad_cnt; i++) {
        uint8_t t = ad_types[i];
        if (t == 2 || t == 4 || t == 6 || t == 8) {
            bt_mesh_lib_log_error("Invalid AD Type 0x%02x", t);
            return;
        }
        for (uint32_t j = i + 1; j < ad_cnt; j++) {
            if (ad_types[j] == t) {
                bt_mesh_lib_log_error("Same AD Type 0x%02x exists", t);
                return;
            }
        }
    }

    /* rpr_srv.c.o +0x214 (log_compressed +0x1b6): the report without a UUID carries the
     * requested AD types (a4 = ADTypeFilterCount, a5 = the filter). */
    if (*(uint16_t *)((uint8_t *)buf + 4) == 0) {
        send_rpr_ext_scan_report(model, ctx, 0, NULL, ad_cnt, (uint32_t)(uintptr_t)ad_types, NULL);
        bt_mesh_lib_log_info("ExtScnStrWithNoUid");
        return;
    }

    const uint8_t *uuid = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, 16);
    uint8_t timeout = bt_mesh_ext_buf_simple_pull_u8(buf);
    if ((uint8_t)(timeout - 1) > 20) {
        bt_mesh_lib_log_error("Invalid Extended Scan Timeout 0x%02x", timeout);
        return;
    }

    if (!uuid) {
        send_rpr_ext_scan_report(model, ctx, 0, NULL, ad_cnt, (uint32_t)(uintptr_t)ad_types, NULL);
        bt_mesh_lib_log_info("ExtScnStrWithNoUid");
        return;
    }

    uint8_t *ext = NULL;
    for (uint32_t i = 0; ; i++) {
        uint16_t max_ext = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 34);
        if (i >= max_ext) {
            bt_mesh_lib_log_error("Extended Scan Procedure is full!");
#ifdef BLE_MESH_LOG_COMPRESSED
            /* log_compressed rpr_srv.c.o +0x1a0..0x1ae: a tail call (the standard build inlines it). */
            send_rpr_ext_scan_report(model, ctx, 3, uuid, 0, 0, NULL);
            return;
#endif
            if (!bt_mesh_ext_model_get_user_data(model)) {
                bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
                return;
            }
            uint8_t tag = bt_mesh_ext_msg_ctx_get_send_tag(ctx);
            bt_mesh_ext_msg_ctx_set_send_tag(ctx, (uint8_t)(tag | 1U));
            uint8_t msg_data[31];
            struct net_buf_simple msg = {
                .data = msg_data,
                .len = 0,
                .size = 31,
                .__buf = msg_data,
            };
            bt_mesh_ext_model_msg_init(&msg, 0x8057);
            bt_mesh_ext_buf_simple_add_u8(&msg, 3);
            bt_mesh_ext_buf_simple_add_mem(&msg, uuid, 16);
            bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL);
            return;
        }
        uint8_t *cand = *(uint8_t **)(srv + 52) + i * 172;
        if (cand[5] == 0) {
            ext = cand;
            break;
        }
    }

    if (bt_mesh_timer_alloc(ext + 164, rpr_ext_scan_timeout) != 0) {
        bt_mesh_lib_log_error("Failed to init timer for extended scan");
        return;
    }
    bt_mesh_ext_timer_set_user_data(*(void **)(ext + 164), ext);
    ext[5] = ad_cnt;
    *(void **)ext = srv;
    for (uint32_t i = 0; i < ad_cnt; i++) {
        ext[8 + i * 8] = ad_types[i];
    }
    memcpy(ext + 137, uuid, 16);
    ext[160] = timeout;
    *(uint16_t *)(ext + 168) = bt_mesh_ext_msg_ctx_get_addr(ctx);
    *(uint16_t *)(ext + 170) = bt_mesh_ext_msg_ctx_get_net_idx(ctx);
    bt_mesh_ext_timer_submit(*(void **)(ext + 164), (uint32_t)timeout * 1000U);

    uint8_t *base = *(uint8_t **)(srv + 52);
    struct rpr_ext_scan_start_evt evt = {0};
    evt.model = *(void **)srv;
    evt.ad_count = ext[5];
    evt.net_idx = *(uint16_t *)(ext + 170);
    evt.addr = *(uint16_t *)(ext + 168);
    evt.timeout = ext[160];
    evt.index = (uint8_t)((ext - base) / 172);
    if (evt.ad_count != 0) {
        uint8_t *ad_buf = (uint8_t *)bt_mesh_ext_calloc(evt.ad_count);
        evt.ad_types = ad_buf;
        if (!ad_buf) {
            bt_mesh_lib_log_error("%s, Out of memory", "notify_rpr_ext_scan_start_event");
            return;
        }
        for (uint32_t i = 0; i < evt.ad_count; i++) {
            ad_buf[i] = ext[8 + i * 8];
        }
    }

    memcpy(evt.uuid, srv + 32, 16);
    bt_mesh_lib_log_info("RprExtScnForUidStr:%s", bt_hex(srv + 32, 16));
    typedef void (*evt_cb_t)(uint8_t, const void *, uint32_t);
    evt_cb_t cb = *(evt_cb_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 724);
    uint8_t evt_id = *((const uint8_t *)bt_mesh_ext_config_get() + 129);
    cb(evt_id, &evt, 36);

    if (evt.ad_types) {
        bt_mesh_ext_free(evt.ad_types);
    }
}
