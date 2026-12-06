/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly supplies relocations for the five log strings, but not
 * their contents. The defaults below are substitutes. For byte-exact
 * logging, define these macros with the corresponding strings from df_proxy.c.o.
 */
#ifndef DF_PROXY_LC0
#define DF_PROXY_LC0 "%s: Invalid argument"
#endif
#ifndef DF_PROXY_LC3
#define DF_PROXY_LC3 "Directed Proxy Capabilities Status: len %u, data %s"
#endif
#ifndef DF_PROXY_LC4
#define DF_PROXY_LC4 "%s: Out of memory"
#endif
#ifndef DF_PROXY_LC5
#define DF_PROXY_LC5 "Network encode failed (%d)"
#endif
#ifndef DF_PROXY_LC6
#define DF_PROXY_LC6 "Proxy send failed (%d)"
#endif

struct mesh_simple_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
};

typedef uint8_t (*subnet_u8_fn)(void *subnet);
typedef int (*proxy_send_fn)(void *proxy, uint8_t type,
                             struct mesh_simple_buf *buf);

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4 &&
               sizeof(int) == 4, "Requires the RV32 ILP32 ABI");
_Static_assert(sizeof(subnet_u8_fn) == 4 && sizeof(proxy_send_fn) == 4,
               "Requires 32-bit function pointers");
_Static_assert(offsetof(struct mesh_simple_buf, data) == 0 &&
               offsetof(struct mesh_simple_buf, len) == 4 &&
               offsetof(struct mesh_simple_buf, size) == 6 &&
               offsetof(struct mesh_simple_buf, storage) == 8 &&
               sizeof(struct mesh_simple_buf) == 12,
               "Unexpected simple buffer layout");

extern void bt_mesh_ext_buf_simple_reserve(struct mesh_simple_buf *, size_t);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct mesh_simple_buf *, uint8_t);
extern const void *bt_mesh_ext_funcs_get(void);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const char *bt_hex(const void *, size_t);
extern void bt_mesh_lib_log_debug(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_free(void *);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_addr(void *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_cred(void *, uint8_t);
extern void bt_mesh_ext_net_tx_set_sub(void *, void *);
extern void bt_mesh_ext_net_tx_set_ctx(void *, void *);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern void bt_mesh_ext_net_tx_set_src(void *, uint16_t);
extern int bt_mesh_ext_net_encode(void *, struct mesh_simple_buf *, bool);

int bt_mesh_directed_proxy_server_directed_proxy_caps_status_send(
    void *proxy, void *subnet)
{
    if (proxy == NULL || subnet == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    _Alignas(4) uint8_t storage[29];
    struct mesh_simple_buf buf = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .storage = storage,
    };

    bt_mesh_ext_buf_simple_reserve(&buf, 10);
    bt_mesh_ext_buf_simple_add_u8(&buf, 4);

    subnet_u8_fn get_status;
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    memcpy(&get_status, funcs + 376, sizeof(get_status));
    bt_mesh_ext_buf_simple_add_u8(&buf, get_status(subnet));

    funcs = bt_mesh_ext_funcs_get();
    memcpy(&get_status, funcs + 400, sizeof(get_status));
    bt_mesh_ext_buf_simple_add_u8(&buf, get_status(subnet));

    uint16_t len = buf.len;
    bt_mesh_lib_log_debug("len %u bytes: %s", (unsigned int)len, bt_hex(buf.data, len));

    void *ctx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[42]);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    void *tx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[38]);
    if (tx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(ctx);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_net_idx(ctx, bt_mesh_ext_sub_get_net_idx(subnet));
    bt_mesh_ext_msg_ctx_set_app_idx(ctx, UINT16_MAX);
    bt_mesh_ext_msg_ctx_set_addr(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 0);

    bt_mesh_ext_net_tx_set_sub(tx, subnet);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());

    int status = bt_mesh_ext_net_encode(tx, &buf, true);
    if (status != 0) {
        bt_mesh_lib_log_error("Encoding directed proxy capabilities status failed (err %d)", status);
    } else {
        proxy_send_fn send;
        funcs = bt_mesh_ext_funcs_get();
        memcpy(&send, funcs + 124, sizeof(send));
        status = send(proxy, 2, &buf);
        if (status != 0)
            bt_mesh_lib_log_error("Failed to send directed proxy capabilities status (err %d)", status);
    }

    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return status;
}
