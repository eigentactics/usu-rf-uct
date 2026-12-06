/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_be16(void *buf, uint16_t val);
extern void bt_mesh_add_uar_be(void *buf, void *uar);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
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
extern const uint8_t path_req_send_cb[];

struct simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

int send_path_request(void *disc_ptr)
{
    uint8_t uar[4] = {0, 0, 0, 0};
    uint8_t data[12];
    struct simple_buf buf = { data, 0, 12, data };

    uint8_t *disc = (uint8_t *)disc_ptr;
    if (!*(void **)(disc + 4)) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (!*(void **)(disc + 8)) {
        if (*(uint16_t *)(disc + 16) == bt_mesh_ext_primary_addr()) {
            bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
            return -22;
        }
    }

    uint8_t on_behalf = disc[19];
    void **funcs = (void **)bt_mesh_ext_funcs_get();
    uint32_t (*fn436)(void *) = (uint32_t (*)(void *))funcs[436 / 4];
    uint32_t v436 = fn436(*(void **)(disc + 4));

    funcs = (void **)bt_mesh_ext_funcs_get();
    uint32_t (*fn444)(void *) = (uint32_t (*)(void *))funcs[444 / 4];
    uint32_t v444 = fn444(*(void **)(disc + 4));

    uint8_t flags = (uint8_t)((((uint32_t)on_behalf << 7) | (v436 << 4) | (v444 << 2) | ((*(uint32_t *)(disc + 24) & 1u) << 1)) & 0xfeu);
    bt_mesh_ext_buf_simple_add_u8(&buf, flags);
    bt_mesh_ext_buf_simple_add_u8(&buf, disc[23]);

    if (*(uint16_t *)(disc + 16) == bt_mesh_ext_primary_addr()) {
        bt_mesh_ext_buf_simple_add_u8(&buf, 0);
    } else {
        bt_mesh_ext_buf_simple_add_u8(&buf, disc[56]);
    }

    bt_mesh_ext_buf_simple_add_be16(&buf, *(uint16_t *)(disc + 34));

    {
        uint8_t sec = disc[18];
        uint16_t addr = *(uint16_t *)(disc + 16);
        uint16_t hdr = (uint16_t)((addr << 1) | (sec != 0));
        uar[0] = (uint8_t)(hdr & 0xffu);
        uar[1] = (uint8_t)(hdr >> 8);
        uar[2] = (uint8_t)(sec + 1u);
        bt_mesh_add_uar_be(&buf, uar);
    }

    if (disc[19] != 0) {
        uint8_t sec2 = disc[22];
        uint16_t addr2 = *(uint16_t *)(disc + 20);
        uint16_t hdr2 = (uint16_t)((addr2 << 1) | (sec2 != 0));
        uar[0] = (uint8_t)(hdr2 & 0xffu);
        uar[1] = (uint8_t)(hdr2 >> 8);
        uar[2] = (uint8_t)(sec2 + 1u);
        bt_mesh_add_uar_be(&buf, uar);
    }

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

    bt_mesh_ext_msg_ctx_set_net_idx(ctx, bt_mesh_ext_sub_get_net_idx(*(void **)(disc + 4)));
    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xffff);
    bt_mesh_ext_msg_ctx_set_addr(ctx, 0xfffb);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 2);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 2);
    bt_mesh_ext_net_tx_set_sub(tx, *(void **)(disc + 4));
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    int ret = bt_mesh_ext_ctl_send(tx, 11, buf.data, buf.len, (void *)path_req_send_cb, disc);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return ret;
}
