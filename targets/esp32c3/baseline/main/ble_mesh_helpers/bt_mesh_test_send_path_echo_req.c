/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes of .LC0 and .LC1.
 * Define these macros as the original string literals, or supply the
 * corresponding NUL-terminated byte arrays at link time.
 */
#ifndef PATH_ECHO_LC0
extern const char bt_mesh_test_path_echo_lc0[];
#define PATH_ECHO_LC0 bt_mesh_test_path_echo_lc0
#endif

#ifndef PATH_ECHO_LC1
extern const char bt_mesh_test_path_echo_lc1[];
#define PATH_ECHO_LC1 bt_mesh_test_path_echo_lc1
#endif

struct bt_mesh_subnet;
struct bt_mesh_msg_ctx;
struct bt_mesh_net_tx;
struct bt_mesh_send_cb;

extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);

extern void bt_mesh_ext_msg_ctx_set_app_idx(struct bt_mesh_msg_ctx *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_addr(struct bt_mesh_msg_ctx *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(struct bt_mesh_msg_ctx *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_cred(struct bt_mesh_msg_ctx *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_tag(struct bt_mesh_msg_ctx *, uint8_t);

extern void bt_mesh_ext_net_tx_set_sub(struct bt_mesh_net_tx *,
                                       struct bt_mesh_subnet *);
extern void bt_mesh_ext_net_tx_set_ctx(struct bt_mesh_net_tx *,
                                       struct bt_mesh_msg_ctx *);
extern void bt_mesh_ext_net_tx_set_src(struct bt_mesh_net_tx *, uint16_t);
extern void bt_mesh_ext_net_tx_set_xmit(struct bt_mesh_net_tx *, uint8_t);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern uint8_t bt_mesh_direct_ctl_net_transmit_get(void);
extern int bt_mesh_ext_ctl_send(struct bt_mesh_net_tx *, uint8_t,
                                const void *, size_t,
                                const struct bt_mesh_send_cb *, void *);

int bt_mesh_test_send_path_echo_req(struct bt_mesh_subnet *sub, uint16_t dst)
{
    const unsigned char *config;
    struct bt_mesh_msg_ctx *ctx;
    struct bt_mesh_net_tx *tx;
    int result;

    if (sub == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    config = bt_mesh_ext_config_get();
    ctx = bt_mesh_ext_calloc(config[42]);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    config = bt_mesh_ext_config_get();
    tx = bt_mesh_ext_calloc(config[38]);
    if (tx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(ctx);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, UINT16_MAX);
    bt_mesh_ext_msg_ctx_set_addr(ctx, dst);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 127);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 2);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 2);

    bt_mesh_ext_net_tx_set_sub(tx, sub);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    result = bt_mesh_ext_ctl_send(tx, 14, NULL, 0, NULL, NULL);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return result;
}
