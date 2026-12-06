/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct bt_mesh_subnet;
struct bt_mesh_send_cb;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

typedef uint8_t (*private_identity_query_fn)(struct bt_mesh_subnet *);

struct bt_mesh_ext_funcs_view {
    unsigned char reserved[652];
    private_identity_query_fn private_identity_query;
};

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(sizeof(struct net_buf_simple) == 12, "buffer ABI mismatch");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "buffer ABI mismatch");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "buffer ABI mismatch");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "buffer ABI mismatch");
_Static_assert(offsetof(struct bt_mesh_ext_funcs_view, private_identity_query)
               == 652, "function table ABI mismatch");

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct net_buf_simple *);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern struct bt_mesh_subnet *bt_mesh_ext_subnet_get(uint16_t);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *, uint16_t);
extern const struct bt_mesh_ext_funcs_view *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_model_send(struct bt_mesh_model *,
                                 struct bt_mesh_msg_ctx *,
                                 struct net_buf_simple *,
                                 const struct bt_mesh_send_cb *, void *);
extern int bt_mesh_lib_log_error(const char *, ...);

/*
 * The disassembly identifies .LC0 and .LC4 but does not include their bytes.
 * Supply their original NUL-terminated contents under these link-visible
 * names. Guessed format strings would change the observable logger calls.
 */

int private_node_identity_get(struct bt_mesh_model *model,
                              struct bt_mesh_msg_ctx *ctx,
                              struct net_buf_simple *request)
{
    uint16_t net_idx = bt_mesh_ext_buf_simple_pull_le16(request);

    if (net_idx >= 0x1000u)
        return bt_mesh_lib_log_error("Invalid MPB NetKeyIndex 0x%04x",
                                     (int)net_idx);

    _Alignas(4) uint8_t storage[10];
    struct net_buf_simple response = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&response, UINT32_C(0x8068));

    struct bt_mesh_subnet *subnet = bt_mesh_ext_subnet_get(net_idx);
    uint8_t identity;

    if (subnet != NULL) {
        bt_mesh_ext_buf_simple_add_u8(&response, 0);
        const struct bt_mesh_ext_funcs_view *funcs = bt_mesh_ext_funcs_get();
        identity = funcs->private_identity_query(subnet);
    } else {
        bt_mesh_ext_buf_simple_add_u8(&response, 4);
        identity = 0;
    }

    bt_mesh_ext_buf_simple_add_le16(&response, net_idx);
    bt_mesh_ext_buf_simple_add_u8(&response, identity);

    if (bt_mesh_ext_model_send(model, ctx, &response, NULL, NULL) != 0)
        return bt_mesh_lib_log_error("Unable to send Private Node Identity Status");

    return 0;
}
