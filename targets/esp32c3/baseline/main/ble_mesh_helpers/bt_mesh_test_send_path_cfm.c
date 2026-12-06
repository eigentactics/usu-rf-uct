/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct mesh_simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *base;
};

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4 &&
               sizeof(long) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct mesh_simple_buf, data) == 0 &&
               offsetof(struct mesh_simple_buf, len) == 4 &&
               offsetof(struct mesh_simple_buf, size) == 6 &&
               offsetof(struct mesh_simple_buf, base) == 8 &&
               sizeof(struct mesh_simple_buf) == 12, "unexpected buffer layout");

extern void bt_mesh_ext_buf_simple_add_be16(struct mesh_simple_buf *, uint16_t);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_free(void *);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_addr(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *, uint8_t);
extern void bt_mesh_ext_net_tx_set_sub(void *, void *);
extern void bt_mesh_ext_net_tx_set_ctx(void *, void *);
extern void bt_mesh_ext_net_tx_set_src(void *, uint16_t);
extern void bt_mesh_ext_net_tx_set_xmit(void *, uint8_t);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern uint8_t bt_mesh_direct_ctl_net_transmit_get(void);
extern int bt_mesh_ext_ctl_send(void *, uint8_t, void *, size_t,
                               const void *, void *);
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * The listing does not include the bytes of .LC0 or .LC1. These defaults
 * preserve the logging calls, but not necessarily their exact text.
 * Define these macros to the original literals for byte-exact diagnostics.
 */
#ifndef PATH_CFM_LC0
#define PATH_CFM_LC0 "%s: invalid subnet"
#endif
#ifndef PATH_CFM_LC1
#define PATH_CFM_LC1 "%s: out of memory"
#endif

int bt_mesh_test_send_path_cfm(void *sub, uint16_t first, uint16_t second)
{
    _Alignas(4) uint8_t payload[4];
    struct mesh_simple_buf buf = { payload, 0, sizeof(payload), payload };
    void *ctx;
    void *tx;
    int result;

    if (sub == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    bt_mesh_ext_buf_simple_add_be16(&buf, first);
    bt_mesh_ext_buf_simple_add_be16(&buf, second);

    ctx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[42]);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    tx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[38]);
    if (tx == NULL) {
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

    result = bt_mesh_ext_ctl_send(tx, 13, buf.data, buf.len, NULL, NULL);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return result;
}
