/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly identifies the log formats only as .LC0 and .LC1.
 * Define these macros to the original string literals if the object's
 * read-only data is available. The defaults preserve the log calls,
 * but cannot guarantee identical diagnostic text.
 */
#ifndef PATH_REPLY_INVALID_FORMAT
#define PATH_REPLY_INVALID_FORMAT "%s: invalid argument"
#endif
#ifndef PATH_REPLY_NOMEM_FORMAT
#define PATH_REPLY_NOMEM_FORMAT "%s: allocation failed"
#endif

struct path_reply_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
};

struct path_reply_uar {
    uint16_t header;
    uint8_t count;
    uint8_t reserved;
};

typedef uint8_t (*path_reply_subnet_fn)(void *);

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(sizeof(path_reply_subnet_fn) == 4, "requires RV32 function pointers");
_Static_assert(offsetof(struct path_reply_buf, len) == 4, "buffer length offset");
_Static_assert(offsetof(struct path_reply_buf, size) == 6, "buffer size offset");
_Static_assert(offsetof(struct path_reply_buf, storage) == 8, "buffer storage offset");
_Static_assert(sizeof(struct path_reply_uar) == 4, "UAR layout");

extern void bt_mesh_ext_buf_simple_add_u8(struct path_reply_buf *, uint8_t);
extern void bt_mesh_ext_buf_simple_add_be16(struct path_reply_buf *, uint16_t);
extern const void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_add_uar_be(struct path_reply_buf *, const void *);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_addr(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *, unsigned int);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *, unsigned int);
extern void bt_mesh_ext_net_tx_set_sub(void *, void *);
extern void bt_mesh_ext_net_tx_set_ctx(void *, void *);
extern void bt_mesh_ext_net_tx_set_src(void *, uint16_t);
extern uint8_t bt_mesh_direct_ctl_net_transmit_get(void);
extern void bt_mesh_ext_net_tx_set_xmit(void *, uint8_t);
extern int bt_mesh_ext_ctl_send(void *, uint8_t, const void *, size_t,
                                const void *, void *);
extern void bt_mesh_ext_free_buf(void *);
extern void bt_mesh_ext_free(void *);
extern void bt_mesh_lib_log_error(const char *, ...);

int bt_mesh_test_send_path_reply(void *subnet, uint16_t origin,
                                 uint16_t source, uint32_t count,
                                 uint16_t destination, uint32_t flag5,
                                 uint32_t flag6, const void *extra_uar)
{
    _Alignas(4) struct path_reply_uar source_uar = {
        (uint16_t)(((uint32_t)source << 1) | (count >= 2u)),
        (uint8_t)count,
        0
    };
    _Alignas(4) uint8_t payload[10];
    struct path_reply_buf buf = { payload, 0, sizeof(payload), payload };

    if (subnet == NULL || ((flag6 & 1u) != 0u && extra_uar == NULL)) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint8_t flags = (uint8_t)(
        (((destination != 0u && destination < 0x8000u) ? 0x80u : 0u) |
         (flag6 << 6) | (flag5 << 5)) & 0xe0u);
    bt_mesh_ext_buf_simple_add_u8(&buf, flags);
    bt_mesh_ext_buf_simple_add_be16(&buf, origin);

    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    path_reply_subnet_fn subnet_value;
    __builtin_memcpy(&subnet_value, funcs + 460, sizeof(subnet_value));
    bt_mesh_ext_buf_simple_add_u8(&buf, subnet_value(subnet));

    if (source != 0u && source < 0x8000u)
        bt_mesh_add_uar_be(&buf, &source_uar);
    if (flag6 != 0u)
        bt_mesh_add_uar_be(&buf, extra_uar);

    void *ctx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[42]);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    void *tx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[38]);
    if (tx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free_buf(ctx);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, UINT16_MAX);
    bt_mesh_ext_msg_ctx_set_addr(ctx, destination);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 2);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 2);
    bt_mesh_ext_net_tx_set_sub(tx, subnet);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, source);
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    int result = bt_mesh_ext_ctl_send(tx, 12, buf.data, buf.len, NULL, NULL);
    bt_mesh_ext_free_buf(ctx);
    bt_mesh_ext_free(tx);
    return result;
}
