/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly gives relocations for the log strings, but not their
 * contents. To preserve the log calls exactly, link this unit against the
 * original objects named below. Export those data symbols (and solic_tx_src
 * if local) from the archive member or a data-only companion object. Do not
 * link the original definition of bt_mesh_proxy_client_solic_send alongside
 * this one.
 */

static const char original_func_name[] = "bt_mesh_proxy_client_solic_send";

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

struct simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
};

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4, "ILP32 required");
_Static_assert(offsetof(struct simple_buf, data) == 0 &&
               offsetof(struct simple_buf, len) == 4 &&
               offsetof(struct simple_buf, size) == 6 &&
               offsetof(struct simple_buf, storage) == 8 &&
               sizeof(struct simple_buf) == 12, "unexpected buffer layout");

extern unsigned char *solic_tx_src;
extern uint8_t __meshlib_var_BLE_MESH_ADV_PROXY_SOLIC;

extern void bt_mesh_lib_log_debug(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);

extern void *bt_mesh_ext_elem_find(uint16_t);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_subnet_get(uint16_t);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_free(void *);

extern void bt_mesh_ext_msg_ctx_set_net_idx(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_addr(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *, unsigned int);

extern void bt_mesh_ext_net_tx_set_sub(void *, void *);
extern void bt_mesh_ext_net_tx_set_ctx(void *, void *);
extern void bt_mesh_ext_net_tx_set_src(void *, uint16_t);
extern uint16_t bt_mesh_ext_net_tx_get_app_idx(void *);
extern uint16_t bt_mesh_ext_net_tx_get_addr(void *);
extern uint16_t bt_mesh_ext_net_tx_get_src(void *);
extern uint8_t bt_mesh_ext_net_tx_get_send_ttl(void *);
extern void *bt_mesh_ext_net_tx_get_sub(void *);

extern void bt_mesh_ext_buf_simple_reserve(struct simple_buf *, size_t);
extern size_t bt_mesh_ext_buf_simple_tailroom(const struct simple_buf *);
extern void bt_mesh_ext_buf_simple_push_be16(struct simple_buf *, uint16_t);
extern void bt_mesh_ext_buf_simple_push_be24(struct simple_buf *, uint32_t);
extern void bt_mesh_ext_buf_simple_push_u8(struct simple_buf *, uint8_t);

extern unsigned int bt_mesh_ext_sub_get_kr_flag(void *);
extern uint8_t bt_mesh_ext_sub_get_keys_nid(void *, unsigned int);
extern const uint8_t *bt_mesh_ext_sub_get_keys_enc(void *, unsigned int);
extern const uint8_t *bt_mesh_ext_sub_get_keys_privacy(void *, unsigned int);
extern int bt_mesh_ext_net_encrypt(const uint8_t *, struct simple_buf *,
                                   uint32_t, unsigned int, unsigned int);
extern int bt_mesh_ext_net_obfuscate(uint8_t *, uint32_t, const uint8_t *);
extern const char *bt_hex(const void *, size_t);

extern void *bt_mesh_ext_adv_create(uint8_t, uint8_t);
extern void bt_mesh_ext_buf_add_le16(void *, uint16_t);
extern void bt_mesh_ext_buf_add_u8(void *, uint8_t);
extern void *bt_mesh_ext_buf_add_mem(void *, const void *, size_t);
extern void bt_mesh_ext_adv_send(void *, uint8_t, const void *, void *);
extern void bt_mesh_ext_buf_unref(void *);

int bt_mesh_proxy_client_solic_send(uint16_t net_idx, uint16_t src,
                                   uint16_t dst)
{
    uint8_t storage[18];
    struct simple_buf buf = { storage, 0, sizeof(storage), storage };
    unsigned char *entry;
    unsigned int i;
    void *sub;
    void *ctx;
    void *tx;
    void *adv;
    uint32_t seq;
    unsigned int kr;
    uint8_t nid;
    const uint8_t *enc;
    const uint8_t *privacy;
    int rc;

    bt_mesh_lib_log_debug("ProxyClientSolicSend, NetIdx 0x%04x Ssrc 0x%04x Dst 0x%04x", net_idx, src, dst);
    if (src == 0 || src >= 0x8000u || bt_mesh_ext_elem_find(src) == NULL) {
        bt_mesh_lib_log_error("Invalid SSRC 0x%04x", src);
        return -22;
    }

    bt_mesh_lib_log_debug("FindProxyClientSolic, Ssrc 0x%04x", src);
    for (i = 0; i < *(const alias_u16 *)(bt_mesh_ext_config_get() + 18); ++i) {
        const size_t offset = 8u * i;
        if (*(const alias_u16 *)(solic_tx_src + offset) == src) {
            bt_mesh_lib_log_debug("SolicTxSrcFound");
            entry = (unsigned char *)((uintptr_t)solic_tx_src + offset);
            goto have_entry;
        }
    }

    for (i = 0; i < *(const alias_u16 *)(bt_mesh_ext_config_get() + 18); ++i) {
        const size_t offset = 8u * i;
        if (*(const alias_u16 *)(solic_tx_src + offset) == 0) {
            bt_mesh_lib_log_debug("SolicTxSrcAllocated");
            entry = solic_tx_src + offset;
            *(alias_u16 *)entry = src;
            *(alias_u32 *)(entry + 4) = 0;
            (void)bt_mesh_ext_config_get();
            entry = (unsigned char *)((uintptr_t)solic_tx_src + offset);
            goto have_entry;
        }
    }

    bt_mesh_lib_log_error("Client Solic SRC is full!");
    goto no_entry;

have_entry:
    if (entry == NULL)
        goto no_entry;

    if (*(const alias_u32 *)(entry + 4) == UINT32_C(0x00ffffff)) {
        bt_mesh_lib_log_warn("SSEQ reaches maximum value, SSRC 0x%04x", *(const alias_u16 *)entry);
        return 0;
    }

    sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == NULL) {
        bt_mesh_lib_log_error("Subnet 0x%04x not found", net_idx);
        return -5;
    }

    ctx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[42]);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", original_func_name);
        return -12;
    }

    tx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[38]);
    if (tx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", original_func_name);
        bt_mesh_ext_free(ctx);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_net_idx(ctx, net_idx);
    bt_mesh_ext_msg_ctx_set_app_idx(ctx, UINT16_MAX);
    bt_mesh_ext_msg_ctx_set_addr(ctx, dst);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 0);

    bt_mesh_ext_net_tx_set_sub(tx, sub);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, src);
    bt_mesh_ext_buf_simple_reserve(&buf, 10);

    seq = *(const alias_u32 *)(entry + 4);
    bt_mesh_lib_log_debug("ProxyClientSolicPDUEncode, Sseq 0x%08lx", seq);
    if (bt_mesh_ext_net_tx_get_app_idx(tx) != UINT16_MAX) {
        bt_mesh_lib_log_error("Invalid CTL 0 for Solic PDU");
        rc = -22;
        goto encode_error;
    }
    if (bt_mesh_ext_buf_simple_tailroom(&buf) < 8) {
        bt_mesh_lib_log_error("Insufficient MIC space for Solic PDU");
        rc = -22;
        goto encode_error;
    }

    bt_mesh_ext_buf_simple_push_be16(&buf, bt_mesh_ext_net_tx_get_addr(tx));
    bt_mesh_ext_buf_simple_push_be16(&buf, bt_mesh_ext_net_tx_get_src(tx));
    bt_mesh_ext_buf_simple_push_be24(&buf, seq);
    bt_mesh_ext_buf_simple_push_u8(
        &buf, (uint8_t)(bt_mesh_ext_net_tx_get_send_ttl(tx) | 0x80u));

    sub = bt_mesh_ext_net_tx_get_sub(tx);
    kr = bt_mesh_ext_sub_get_kr_flag(sub);
    nid = bt_mesh_ext_sub_get_keys_nid(sub, kr);
    kr = bt_mesh_ext_sub_get_kr_flag(sub);
    enc = bt_mesh_ext_sub_get_keys_enc(sub, kr);
    kr = bt_mesh_ext_sub_get_kr_flag(sub);
    privacy = bt_mesh_ext_sub_get_keys_privacy(sub, kr);

    bt_mesh_ext_buf_simple_push_u8(&buf, nid);
    rc = bt_mesh_ext_net_encrypt(enc, &buf, 0, 1, 1);
    if (rc != 0)
        goto encode_error;

    rc = bt_mesh_ext_net_obfuscate(buf.data, 0, privacy);
    if (rc != 0)
        goto encode_error;

    bt_mesh_lib_log_info("Send Solic PDU %s", bt_hex(buf.data, buf.len));
    adv = bt_mesh_ext_adv_create(__meshlib_var_BLE_MESH_ADV_PROXY_SOLIC, 0);
    if (adv == NULL) {
        bt_mesh_lib_log_error("Out of Solic PDU buffers");
        rc = -105;
        goto cleanup;
    }

    bt_mesh_ext_buf_add_le16(adv, 0x1859);
    bt_mesh_ext_buf_add_u8(adv, 0);
    bt_mesh_ext_buf_add_mem(adv, buf.data, buf.len);
    bt_mesh_ext_adv_send(adv, 8, NULL, NULL);
    bt_mesh_ext_buf_unref(adv);
    *(alias_u32 *)(entry + 4) += UINT32_C(1);
    goto cleanup;

encode_error:
    bt_mesh_lib_log_error("Encoding Solic PDU failed (err %d)", rc);
cleanup:
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return rc;

no_entry:
    bt_mesh_lib_log_error("Solic SRC not found, SSRC 0x%04x", src);
    return -5;
}
