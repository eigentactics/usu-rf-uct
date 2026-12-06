/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void bt_mesh_ext_buf_simple_reserve(void *buf, size_t reserve);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t value);
extern const void *bt_mesh_ext_funcs_get(void);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *ctx, uint8_t cred);
extern void bt_mesh_ext_net_tx_set_sub(void *tx, void *sub);
extern void bt_mesh_ext_net_tx_set_ctx(void *tx, void *ctx);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern void bt_mesh_ext_net_tx_set_src(void *tx, uint16_t src);
extern int bt_mesh_ext_net_encode(void *tx, void *buf, _Bool proxy);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The listing gives the relocations for .LC1, .LC2, and .LC3, but not
 * their contents. Override these fallback formats with the original
 * literals if exact error-log text is required.
 */
#ifndef BT_MESH_TEST_LC1
#define BT_MESH_TEST_LC1 "%s: allocation failed"
#endif
#ifndef BT_MESH_TEST_LC2
#define BT_MESH_TEST_LC2 "%s: null subnet"
#endif
#ifndef BT_MESH_TEST_LC3
#define BT_MESH_TEST_LC3 "%s: invalid buffer or insufficient capacity"
#endif

typedef uint8_t (*subnet_status_fn)(void *sub);

static subnet_status_fn get_status_fn(size_t offset)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    subnet_status_fn fn;

    memcpy(&fn, table + offset, sizeof(fn));
    return fn;
}

int bt_mesh_test_send_directed_proxy_caps_status(void *sub, void *buf)
{
    uint16_t capacity;
    const unsigned char *config;
    void *ctx;
    void *tx;
    int result;

    if (sub == NULL) {
        bt_mesh_lib_log_error("%s, Invalid subnet", __func__);
        return -22;
    }

    if (buf != NULL)
        memcpy(&capacity, (const unsigned char *)buf + 6, sizeof(capacity));

    if (buf == NULL || capacity <= 28) {
        bt_mesh_lib_log_error("%s, Invalid buf", __func__);
        return -22;
    }

    bt_mesh_ext_buf_simple_reserve(buf, 10);
    bt_mesh_ext_buf_simple_add_u8(buf, 4);
    bt_mesh_ext_buf_simple_add_u8(buf, get_status_fn(376)(sub));
    bt_mesh_ext_buf_simple_add_u8(buf, get_status_fn(400)(sub));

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

    bt_mesh_ext_msg_ctx_set_net_idx(ctx, bt_mesh_ext_sub_get_net_idx(sub));
    bt_mesh_ext_msg_ctx_set_app_idx(ctx, UINT16_MAX);
    bt_mesh_ext_msg_ctx_set_addr(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 0);

    bt_mesh_ext_net_tx_set_sub(tx, sub);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());

    result = bt_mesh_ext_net_encode(tx, buf, 1);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return result;
}
