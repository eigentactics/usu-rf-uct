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

_Static_assert(offsetof(struct net_buf_simple, len) == 4, "unexpected len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "unexpected size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "unexpected backing pointer offset");
_Static_assert(sizeof(struct net_buf_simple) == 12, "unexpected buffer layout");

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern int bt_mesh_ext_model_send(struct bt_mesh_model *,
                                 struct bt_mesh_msg_ctx *,
                                 struct net_buf_simple *,
                                 const struct bt_mesh_send_cb *,
                                 void *);

/*
 * Supply this symbol as an alias for the original .LC5, or define it
 * with the exact bytes from that constant. The disassembly shows the
 * relocation but not the constant's contents.
 */

/*
 * RV32 ABI view: the original error path returns with the logger's a0
 * unchanged, whether or not the logger has a source-level return value.
 */
extern int bt_mesh_lib_log_error(const char *, ...);

int send_on_demand_private_proxy_status(struct bt_mesh_model *model,
                                        struct bt_mesh_msg_ctx *ctx,
                                        uint8_t status)
{
    uint8_t storage[7];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x806b));
    bt_mesh_ext_buf_simple_add_u8(&msg, status);

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0)
        return bt_mesh_lib_log_error("Failed to send On-Demand Private Proxy Status");

    return 0;
}
