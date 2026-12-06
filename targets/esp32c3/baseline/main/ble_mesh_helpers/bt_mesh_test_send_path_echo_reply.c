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
    uint8_t *__buf;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct mesh_simple_buf, len) == 4, "buffer ABI");
_Static_assert(offsetof(struct mesh_simple_buf, size) == 6, "buffer ABI");
_Static_assert(offsetof(struct mesh_simple_buf, __buf) == 8, "buffer ABI");
_Static_assert(sizeof(struct mesh_simple_buf) == 12, "buffer ABI");

extern void bt_mesh_ext_buf_simple_add_be16(struct mesh_simple_buf *, uint16_t);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_free(void *);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_addr(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *, uint8_t);
extern void bt_mesh_ext_net_tx_set_sub(void *, void *);
extern void bt_mesh_ext_net_tx_set_ctx(void *, void *);
extern void bt_mesh_ext_net_tx_set_src(void *, uint16_t);
extern uint32_t bt_mesh_direct_ctl_net_transmit_get(void);
extern void bt_mesh_ext_net_tx_set_xmit(void *, uint32_t);
extern int bt_mesh_ext_ctl_send(void *, uint8_t, const uint8_t *, size_t,
                               const void *, void *);
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * The listing identifies .LC0 and .LC1 but omits their bytes. Override
 * these fallback formats with the object literals for exact log output.
 */
#ifndef PATH_ECHO_REPLY_LC0
#define PATH_ECHO_REPLY_LC0 "%s: Invalid subnet"
#endif
#ifndef PATH_ECHO_REPLY_LC1
#define PATH_ECHO_REPLY_LC1 "%s: Out of memory"
#endif

int bt_mesh_test_send_path_echo_reply(void *sub, uint16_t src, uint16_t dst,
                                     uint8_t cred)
{
    _Alignas(4) uint8_t storage[2];
    struct mesh_simple_buf buf = { storage, 0, sizeof(storage), storage };
    void *ctx;
    void *tx;
    int result;

    if (sub == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    bt_mesh_ext_buf_simple_add_be16(&buf, dst);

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

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, UINT16_MAX);
    bt_mesh_ext_msg_ctx_set_addr(ctx, dst);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 127);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, (uint8_t)((cred << 1) & 0xfe));

    bt_mesh_ext_net_tx_set_sub(tx, sub);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, src);
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    result = bt_mesh_ext_ctl_send(tx, 15, buf.data, buf.len, NULL, NULL);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return result;
}
