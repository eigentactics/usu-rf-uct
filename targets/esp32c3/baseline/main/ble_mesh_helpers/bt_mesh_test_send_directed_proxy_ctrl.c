/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern const void *bt_mesh_ext_funcs_get(void);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);

extern void bt_mesh_ext_buf_simple_reserve(void *buf, size_t reserve);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t value);
extern bool bt_mesh_uar_valid(const void *uar);
extern void bt_mesh_add_uar_be(void *buf, const void *uar);

extern uint16_t bt_mesh_ext_sub_get_net_idx(const void *sub);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *ctx, unsigned int cred);
extern void bt_mesh_ext_net_tx_set_sub(void *tx, void *sub);
extern void bt_mesh_ext_net_tx_set_ctx(void *tx, void *ctx);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern void bt_mesh_ext_net_tx_set_src(void *tx, uint16_t src);
extern int bt_mesh_ext_net_encode(void *tx, void *buf, bool proxy);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The listing gives the .LC1–.LC6 relocation names, but not their bytes.
 * These fallback strings preserve the log call sites and argument lists.
 * Define the macros to the archive's literals for exact diagnostic output.
 */
#ifndef DP_CTRL_LC1
#define DP_CTRL_LC1 "%s: allocation failed"
#endif
#ifndef DP_CTRL_LC2
#define DP_CTRL_LC2 "%s: null subnet"
#endif
#ifndef DP_CTRL_LC3
#define DP_CTRL_LC3 "%s: invalid buffer"
#endif
#ifndef DP_CTRL_LC4
#define DP_CTRL_LC4 "%s: invalid directed proxy control"
#endif
#ifndef DP_CTRL_LC5
#define DP_CTRL_LC5 "Invalid directed proxy control value: %u"
#endif
#ifndef DP_CTRL_LC6
#define DP_CTRL_LC6 "Invalid unicast address range"
#endif

typedef unsigned int (*dp_get_word_fn)(const void *);
typedef const void *(*dp_get_uar_fn)(const void *);

_Static_assert(sizeof(dp_get_word_fn) == 4 && sizeof(dp_get_uar_fn) == 4,
               "Expected RV32 function pointer layout");

static dp_get_word_fn dp_load_word_slot(const void *table, size_t offset)
{
    dp_get_word_fn fn;
    memcpy(&fn, (const unsigned char *)table + offset, sizeof fn);
    return fn;
}

static dp_get_uar_fn dp_load_uar_slot(const void *table)
{
    dp_get_uar_fn fn;
    memcpy(&fn, (const unsigned char *)table + 212, sizeof fn);
    return fn;
}

int bt_mesh_test_send_directed_proxy_ctrl(void *sub, void *buf,
                                         const void *ctrl)
{
    uint16_t capacity;

    if (sub == NULL) {
        bt_mesh_lib_log_error("%s, Invalid subnet", __func__);
        return -22;
    }

    if (buf != NULL) {
        memcpy(&capacity, (const unsigned char *)buf + 6, sizeof capacity);
    }
    if (buf == NULL || capacity <= 28) {
        bt_mesh_lib_log_error("%s, Invalid buf", __func__);
        return -22;
    }

    if (ctrl == NULL) {
        bt_mesh_lib_log_error("%s, Invalid cfg", __func__);
        return -22;
    }

    unsigned int opcode = dp_load_word_slot(bt_mesh_ext_funcs_get(), 204)(ctrl);
    if (opcode != 5) {
        bt_mesh_lib_log_error("%s, Invalid cfg", __func__);
        return -22;
    }

    unsigned int use_directed =
        dp_load_word_slot(bt_mesh_ext_funcs_get(), 208)(ctrl);
    const void *uar = dp_load_uar_slot(bt_mesh_ext_funcs_get())(ctrl);

    if (use_directed > 1) {
        bt_mesh_lib_log_error("Invalid Use Directed 0x%02x", use_directed);
        return -22;
    }
    if (use_directed == 1 && !bt_mesh_uar_valid(uar)) {
        bt_mesh_lib_log_error("Invalid Proxy Client Unicast Addr Range");
        return -22;
    }

    bt_mesh_ext_buf_simple_reserve(buf, 10);
    bt_mesh_ext_buf_simple_add_u8(buf, (uint8_t)opcode);
    bt_mesh_ext_buf_simple_add_u8(buf, (uint8_t)use_directed);
    if (use_directed == 1) {
        bt_mesh_add_uar_be(buf, uar);
    }

    const unsigned char *config = bt_mesh_ext_config_get();
    void *ctx = bt_mesh_ext_calloc(config[42]);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    config = bt_mesh_ext_config_get();
    void *tx = bt_mesh_ext_calloc(config[38]);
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

    int result = bt_mesh_ext_net_encode(tx, buf, true);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return result;
}
