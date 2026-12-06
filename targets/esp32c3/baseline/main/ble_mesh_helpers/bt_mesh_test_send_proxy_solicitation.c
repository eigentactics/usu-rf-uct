/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_subnet;
struct bt_mesh_msg_ctx;
struct bt_mesh_net_tx;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(offsetof(struct net_buf_simple, len) == 4, "RV32 buffer layout");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "RV32 buffer layout");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "RV32 buffer layout");
_Static_assert(sizeof(struct net_buf_simple) == 12, "RV32 buffer layout");

extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_error(const char *format, ...);

extern void bt_mesh_ext_buf_simple_reserve(struct net_buf_simple *, size_t);
extern size_t bt_mesh_ext_buf_simple_tailroom(struct net_buf_simple *);
extern void bt_mesh_ext_buf_simple_push_be16(struct net_buf_simple *, uint16_t);
extern void bt_mesh_ext_buf_simple_push_be24(struct net_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_push_u8(struct net_buf_simple *, uint8_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern void *bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *,
                                           const void *, size_t);

extern uint16_t bt_mesh_ext_sub_get_net_idx(struct bt_mesh_subnet *);
extern bool bt_mesh_ext_sub_get_kr_flag(struct bt_mesh_subnet *);
extern uint8_t bt_mesh_ext_sub_get_keys_nid(struct bt_mesh_subnet *, bool);
extern const uint8_t *bt_mesh_ext_sub_get_keys_enc(struct bt_mesh_subnet *, bool);
extern const uint8_t *bt_mesh_ext_sub_get_keys_privacy(struct bt_mesh_subnet *,
                                                       bool);

extern void bt_mesh_ext_msg_ctx_set_net_idx(struct bt_mesh_msg_ctx *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_app_idx(struct bt_mesh_msg_ctx *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_addr(struct bt_mesh_msg_ctx *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(struct bt_mesh_msg_ctx *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_cred(struct bt_mesh_msg_ctx *, bool);

extern void bt_mesh_ext_net_tx_set_sub(struct bt_mesh_net_tx *,
                                       struct bt_mesh_subnet *);
extern void bt_mesh_ext_net_tx_set_ctx(struct bt_mesh_net_tx *,
                                       struct bt_mesh_msg_ctx *);
extern void bt_mesh_ext_net_tx_set_src(struct bt_mesh_net_tx *, uint16_t);
extern uint16_t bt_mesh_ext_net_tx_get_app_idx(struct bt_mesh_net_tx *);
extern uint16_t bt_mesh_ext_net_tx_get_addr(struct bt_mesh_net_tx *);
extern uint16_t bt_mesh_ext_net_tx_get_src(struct bt_mesh_net_tx *);
extern uint8_t bt_mesh_ext_net_tx_get_send_ttl(struct bt_mesh_net_tx *);
extern struct bt_mesh_subnet *bt_mesh_ext_net_tx_get_sub(struct bt_mesh_net_tx *);

extern int bt_mesh_ext_net_encrypt(const uint8_t *, struct net_buf_simple *,
                                   uint32_t, unsigned int, unsigned int);
extern int bt_mesh_ext_net_obfuscate(uint8_t *, uint32_t, const uint8_t *);

/*
 * The listing identifies the format strings by relocation but does not
 * include their bytes. Override these defaults with the original literals
 * from test.c.o when byte-for-byte diagnostic equivalence is required.
 */
#ifndef BT_MESH_SOL_LC1
#define BT_MESH_SOL_LC1 "%s: allocation failed"
#endif
#ifndef BT_MESH_SOL_LC2
#define BT_MESH_SOL_LC2 "%s: null subnet"
#endif
#ifndef BT_MESH_SOL_LC3
#define BT_MESH_SOL_LC3 "%s: invalid output buffer"
#endif
#ifndef BT_MESH_SOL_LC7
#define BT_MESH_SOL_LC7 "Invalid application key index"
#endif
#ifndef BT_MESH_SOL_LC8
#define BT_MESH_SOL_LC8 "Insufficient buffer tailroom"
#endif
#ifndef BT_MESH_SOL_LC9
#define BT_MESH_SOL_LC9 "Solicitation PDU encoding failed (%d)"
#endif

int bt_mesh_test_send_proxy_solicitation(struct bt_mesh_subnet *sub,
                                         struct net_buf_simple *out,
                                         uint32_t seq, uint16_t src,
                                         uint16_t dst)
{
    uint8_t storage[18];
    struct net_buf_simple pdu = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };
    const unsigned char *config;
    struct bt_mesh_msg_ctx *ctx;
    struct bt_mesh_net_tx *tx;
    struct bt_mesh_subnet *key_sub;
    const uint8_t *enc_key;
    const uint8_t *privacy_key;
    uint8_t nid;
    uint8_t ttl;
    bool kr;
    int err;

    if (sub == NULL) {
        bt_mesh_lib_log_error("%s, Invalid subnet", __func__);
        return -22;
    }
    if (out == NULL || out->size <= 28) {
        bt_mesh_lib_log_error("%s, Invalid buf", __func__);
        return -22;
    }

    bt_mesh_ext_buf_simple_reserve(&pdu, 10);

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
    bt_mesh_ext_msg_ctx_set_addr(ctx, dst);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, false);

    bt_mesh_ext_net_tx_set_sub(tx, sub);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, src);

    if (bt_mesh_ext_net_tx_get_app_idx(tx) != UINT16_MAX) {
        bt_mesh_lib_log_error("Invalid CTL 0 for Solicitation PDU");
        err = -22;
        goto encode_error;
    }
    if (bt_mesh_ext_buf_simple_tailroom(&pdu) <= 7) {
        bt_mesh_lib_log_error("Insufficient MIC space for Solicitation PDU");
        err = -22;
        goto encode_error;
    }

    bt_mesh_ext_buf_simple_push_be16(&pdu, bt_mesh_ext_net_tx_get_addr(tx));
    bt_mesh_ext_buf_simple_push_be16(&pdu, bt_mesh_ext_net_tx_get_src(tx));
    bt_mesh_ext_buf_simple_push_be24(&pdu, seq);
    ttl = bt_mesh_ext_net_tx_get_send_ttl(tx);
    bt_mesh_ext_buf_simple_push_u8(&pdu, (uint8_t)(ttl | 0x80u));

    key_sub = bt_mesh_ext_net_tx_get_sub(tx);
    kr = bt_mesh_ext_sub_get_kr_flag(key_sub);
    nid = bt_mesh_ext_sub_get_keys_nid(key_sub, kr);
    kr = bt_mesh_ext_sub_get_kr_flag(key_sub);
    enc_key = bt_mesh_ext_sub_get_keys_enc(key_sub, kr);
    kr = bt_mesh_ext_sub_get_kr_flag(key_sub);
    privacy_key = bt_mesh_ext_sub_get_keys_privacy(key_sub, kr);

    bt_mesh_ext_buf_simple_push_u8(&pdu, nid);

    err = bt_mesh_ext_net_encrypt(enc_key, &pdu, 0, 1, 1);
    if (err != 0)
        goto encode_error;

    err = bt_mesh_ext_net_obfuscate(pdu.data, 0, privacy_key);
    if (err != 0)
        goto encode_error;

    bt_mesh_ext_buf_simple_add_u8(out, 0);
    bt_mesh_ext_buf_simple_add_mem(out, pdu.data, pdu.len);
    goto cleanup;

encode_error:
    bt_mesh_lib_log_error("Encoding proxy solicitation pdu failed (err %d)", err);
cleanup:
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return err;
}
