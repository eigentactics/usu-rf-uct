/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;
struct bt_mesh_send_cb;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "wrong buffer layout");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "wrong buffer layout");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "wrong buffer layout");
_Static_assert(sizeof(struct net_buf_simple) == 12, "wrong buffer layout");

extern void *brc_srv;

/*
 * The disassembly does not include the bytes of .LC1. Bind this reference
 * to the original constant when linking; a local .LC1 must be made visible
 * to the replacement object.
 */

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern int bt_mesh_ext_model_send(struct bt_mesh_model *,
                                 struct bt_mesh_msg_ctx *,
                                 struct net_buf_simple *,
                                 const struct bt_mesh_send_cb *, void *);

/* On failure the original forwards the logger's raw a0 return value. */
extern int bt_mesh_lib_log_error(const char *, ...);

int send_subnet_bridge_status(struct bt_mesh_model *model,
                              struct bt_mesh_msg_ctx *ctx)
{
    uint8_t storage[7];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x80b3));

    const unsigned char *srv = brc_srv;
    bt_mesh_ext_buf_simple_add_u8(&msg, srv != NULL ? srv[4] : 0);

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) == 0)
        return 0;

    return bt_mesh_lib_log_error("Unable to send Subnet Bridge Status");
}
