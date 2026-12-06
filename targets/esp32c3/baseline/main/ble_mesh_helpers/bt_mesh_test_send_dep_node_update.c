/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct bt_mesh_subnet;
struct bt_mesh_msg_ctx;
struct bt_mesh_net_tx;
struct bt_mesh_send_cb;
struct bt_mesh_uar;

_Static_assert(sizeof(void *) == 4, "Requires the RV32 ILP32 ABI");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "Unexpected len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "Unexpected size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "Unexpected backing pointer offset");
_Static_assert(sizeof(struct net_buf_simple) == 12, "Unexpected buffer descriptor size");

extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern void bt_mesh_ext_buf_simple_add_be16(struct net_buf_simple *, uint16_t);
extern uint16_t bt_mesh_ext_primary_addr(void);
extern void bt_mesh_add_uar_be(struct net_buf_simple *, const struct bt_mesh_uar *);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_free(void *);
extern void bt_mesh_ext_msg_ctx_set_app_idx(struct bt_mesh_msg_ctx *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_addr(struct bt_mesh_msg_ctx *, uint16_t);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(struct bt_mesh_msg_ctx *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_cred(struct bt_mesh_msg_ctx *, uint8_t);
extern void bt_mesh_ext_msg_ctx_set_send_tag(struct bt_mesh_msg_ctx *, uint8_t);
extern void bt_mesh_ext_net_tx_set_sub(struct bt_mesh_net_tx *, struct bt_mesh_subnet *);
extern void bt_mesh_ext_net_tx_set_ctx(struct bt_mesh_net_tx *, struct bt_mesh_msg_ctx *);
extern void bt_mesh_ext_net_tx_set_src(struct bt_mesh_net_tx *, uint16_t);
extern uint8_t bt_mesh_direct_ctl_net_transmit_get(void);
extern void bt_mesh_ext_net_tx_set_xmit(struct bt_mesh_net_tx *, uint8_t);
extern int bt_mesh_ext_ctl_send(struct bt_mesh_net_tx *, uint8_t, void *,
                                size_t, const struct bt_mesh_send_cb *, void *);
extern void bt_mesh_lib_log_error(const char *, ...);

/*
 * The disassembly identifies the log formats as .LC0 and .LC1 but does not
 * show their contents. Override these defaults with the extracted literals
 * if exact error text is required.
 */
#ifndef DEP_NODE_UPDATE_LC0
#define DEP_NODE_UPDATE_LC0 "%s, Invalid parameter"
#endif
#ifndef DEP_NODE_UPDATE_LC1
#define DEP_NODE_UPDATE_LC1 "%s, Out of memory"
#endif

int bt_mesh_test_send_dep_node_update(struct bt_mesh_subnet *subnet,
                                      uint32_t operation,
                                      const struct bt_mesh_uar *range)
{
    _Alignas(4) uint8_t storage[6];
    struct net_buf_simple buf = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    if (subnet == NULL || operation >= 2u || range == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    bt_mesh_ext_buf_simple_add_u8(&buf, (uint8_t)(operation << 7));
    bt_mesh_ext_buf_simple_add_be16(&buf, bt_mesh_ext_primary_addr());
    bt_mesh_add_uar_be(&buf, range);

    const unsigned char *config = bt_mesh_ext_config_get();
    struct bt_mesh_msg_ctx *ctx = bt_mesh_ext_calloc(config[42]);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    config = bt_mesh_ext_config_get();
    struct bt_mesh_net_tx *tx = bt_mesh_ext_calloc(config[38]);
    if (tx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(ctx);
        return -12;
    }

    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xffffu);
    bt_mesh_ext_msg_ctx_set_addr(ctx, 0xfffbu);
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0);
    bt_mesh_ext_msg_ctx_set_send_cred(ctx, 2);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 2);

    bt_mesh_ext_net_tx_set_sub(tx, subnet);
    bt_mesh_ext_net_tx_set_ctx(tx, ctx);
    bt_mesh_ext_net_tx_set_src(tx, bt_mesh_ext_primary_addr());
    bt_mesh_ext_net_tx_set_xmit(tx, bt_mesh_direct_ctl_net_transmit_get());

    int result = bt_mesh_ext_ctl_send(tx, 0x10, buf.data, buf.len, NULL, NULL);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_free(tx);
    return result;
}
