/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_funcs_get(void);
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
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern int bt_mesh_directed_proxy_server_match(void *sub, uint16_t addr);
extern int bt_mesh_subnet_bridge_match(void *sub, uint16_t addr);
extern int bt_mesh_ext_r_mutex_lock(void *mutex);
extern int bt_mesh_ext_r_mutex_unlock(void *mutex);
extern int forwarding_table_entry_path_match(void *entry, uint16_t orig, uint16_t target);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_be16(void *buf, uint16_t val);
extern void bt_mesh_add_uar_be(void *buf, void *uar);
extern void *find_dependent_node(void *fwd, uint16_t addr, int flag);
extern int bt_mesh_ext_ctl_send(void *tx, uint8_t ctl_op, void *data, uint16_t len, void *cb, void *cb_data);
extern const uint8_t path_reply_send_cb[];

struct simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

int send_path_reply(void *disc_ptr, void *param)
{
    uint8_t data[12];
    struct simple_buf buf = { data, 0, 10, data };

    uint8_t *disc = (uint8_t *)disc_ptr;
    if (!*(void **)(disc + 4) || !*(void **)(disc + 12)) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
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

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xffff);
    bt_mesh_ext_msg_ctx_set_addr(ctx, *(uint16_t *)(disc + 36));
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 2);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 2);
    bt_mesh_ext_net_tx_set_sub(tx, *(void **)(disc + 4));
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    uint8_t *p = (uint8_t *)param;
    if (p) {
        int ret = bt_mesh_ext_ctl_send(tx, 12, *(void **)p, *(uint16_t *)(p + 4), (void *)path_reply_send_cb, disc);
        bt_mesh_ext_free(ctx);
        bt_mesh_ext_free(tx);
        return ret;
    }

    int16_t target = *(int16_t *)(disc + 34);
    uint8_t s4 = 0;
    uint32_t s1 = 0;
    if (target > 0) {
        uint32_t c = *(uint32_t *)bt_mesh_ext_config_get();
        if (c & (1u << 14)) {
            void **funcs = (void **)bt_mesh_ext_funcs_get();
            uint32_t (*fn256)(uint16_t, uint16_t) = (uint32_t (*)(uint16_t, uint16_t))funcs[256 / 4];
            uint16_t net_idx = bt_mesh_ext_sub_get_net_idx(*(void **)(disc + 4));
            s4 = (uint8_t)fn256(net_idx, *(uint16_t *)(disc + 34));
        }
        c = *(uint32_t *)bt_mesh_ext_config_get();
        if (c & (1u << 7)) {
            s4 |= (uint8_t)bt_mesh_directed_proxy_server_match(*(void **)(disc + 4), *(uint16_t *)(disc + 34));
        }
        c = *(uint32_t *)bt_mesh_ext_config_get();
        if (c & (1u << 19)) {
            s4 |= (uint8_t)bt_mesh_subnet_bridge_match(*(void **)(disc + 4), *(uint16_t *)(disc + 34));
        }

        void **funcs = (void **)bt_mesh_ext_funcs_get();
        uint32_t (*fn452)(void *) = (uint32_t (*)(void *))funcs[452 / 4];
        uint32_t s5 = fn452(*(void **)(disc + 4));

        funcs = (void **)bt_mesh_ext_funcs_get();
        void *(*get_mutex)(void *) = (void *(*)(void *))funcs[536 / 4];
        bt_mesh_ext_r_mutex_lock(get_mutex(*(void **)(disc + 4)));

        funcs = (void **)bt_mesh_ext_funcs_get();
        void **(*get_list)(void *) = (void **(*)(void *))funcs[540 / 4];
        void *cur = get_list(*(void **)(disc + 4))[0];
        int matched = 0;
        while (cur != NULL) {
            uint16_t prim = bt_mesh_ext_primary_addr();
            if (forwarding_table_entry_path_match(cur, prim, *(uint16_t *)(disc + 16))) {
                matched = 1;
                break;
            }
            cur = *(void **)cur;
        }
        s1 = matched ? 0 : (s5 << 5);

        funcs = (void **)bt_mesh_ext_funcs_get();
        get_mutex = (void *(*)(void *))funcs[536 / 4];
        bt_mesh_ext_r_mutex_unlock(get_mutex(*(void **)(disc + 4)));
        target = *(int16_t *)(disc + 34);
    }

    uint8_t flags = (uint8_t)(((((target > 0) ? 1u : 0u) << 7) | ((uint32_t)s4 << 6) | s1) & 0xe0u);
    bt_mesh_ext_buf_simple_add_u8(&buf, flags);
    bt_mesh_ext_buf_simple_add_be16(&buf, *(uint16_t *)(disc + 16));
    bt_mesh_ext_buf_simple_add_u8(&buf, disc[23]);

    if (*(int16_t *)(disc + 34) > 0) {
        uint8_t *f = *(uint8_t **)(disc + 12);
        uint8_t sec = f[38];
        uint16_t addr = *(uint16_t *)(f + 36);
        uint8_t uar[4] = {0, 0, 0, 0};
        uint16_t hdr = (uint16_t)((addr << 1) | (sec != 0));
        uar[0] = (uint8_t)(hdr & 0xffu);
        uar[1] = (uint8_t)(hdr >> 8);
        uar[2] = (uint8_t)(sec + 1u);
        bt_mesh_add_uar_be(&buf, uar);
    }

    if (s4 != 0) {
        uint8_t *dep = (uint8_t *)find_dependent_node(*(void **)(disc + 12), *(uint16_t *)(disc + 34), 0);
        if (dep) {
            bt_mesh_add_uar_be(&buf, dep + 4);
        } else {
            bt_mesh_lib_log_warn("OBO is true, but Dependent Target not found");
        }
    }

    int ret = bt_mesh_ext_ctl_send(tx, 12, buf.data, buf.len, (void *)path_reply_send_cb, disc);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return ret;
}
