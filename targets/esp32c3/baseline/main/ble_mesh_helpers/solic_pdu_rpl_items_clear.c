/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "unexpected len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "unexpected size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "unexpected backing pointer offset");
_Static_assert(sizeof(struct net_buf_simple) == 12, "unexpected buffer size");

extern unsigned int bt_mesh_raw_uar_size_le(const uint8_t *data);
extern bool bt_mesh_raw_uar_valid_le(const uint8_t *data);
extern uint16_t bt_mesh_raw_uar_range_start_le(const uint8_t *data);
extern uint16_t bt_mesh_raw_uar_range_end_le(const uint8_t *data);
extern void bt_mesh_proxy_server_solic_rpl_clear(uint16_t addr);
extern uint32_t bt_mesh_ext_msg_ctx_get_recv_op(struct bt_mesh_msg_ctx *ctx);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *buf, uint32_t op);
extern void *bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *buf,
                                          const void *data, size_t len);
extern int bt_mesh_ext_model_send(struct bt_mesh_model *model,
                                  struct bt_mesh_msg_ctx *ctx,
                                  struct net_buf_simple *msg,
                                  const void *cb, void *cb_data);
extern const char *bt_hex(const void *data, size_t len);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

/*
 * The listing shows relocations to .LC0, .LC1, and .LC2, but not their
 * contents. Define these macros with the extracted literals to reproduce
 * the original diagnostic text; the defaults are substitutes.
 */
#ifndef SOLIC_RPL_LC0
#define SOLIC_RPL_LC0 "Invalid solicitation address range length: %u"
#endif
#ifndef SOLIC_RPL_LC1
#define SOLIC_RPL_LC1 "Invalid solicitation address range: %s"
#endif
#ifndef SOLIC_RPL_LC2
#define SOLIC_RPL_LC2 "Failed to send Solicitation PDU RPL Items Status"
#endif

void solic_pdu_rpl_items_clear(struct bt_mesh_model *model,
                               struct bt_mesh_msg_ctx *ctx,
                               struct net_buf_simple *buf)
{
    _Alignas(4) uint8_t storage[9];
    struct net_buf_simple reply = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    unsigned int expected = bt_mesh_raw_uar_size_le(buf->data);
    unsigned int len = buf->len;
    if (expected != len) {
        bt_mesh_lib_log_error("Invalid Solic PDU RPL Items Clear (len %d)", len);
        return;
    }

    bool valid = bt_mesh_raw_uar_valid_le(buf->data);
    const uint8_t *data = buf->data;
    if (!valid) {
        bt_mesh_lib_log_error("Invalid UAR:%s", bt_hex(data, buf->len));
        return;
    }

    uint16_t addr = bt_mesh_raw_uar_range_start_le(data);
    while (addr < bt_mesh_raw_uar_range_end_le(buf->data)) {
        uint16_t current = addr;
        addr = (uint16_t)(addr + 1u);
        bt_mesh_proxy_server_solic_rpl_clear(current);
    }

    if (bt_mesh_ext_msg_ctx_get_recv_op(ctx) != 0x8078u) {
        return;
    }

    bt_mesh_ext_model_msg_init(&reply, 0x807au);
    bt_mesh_ext_buf_simple_add_mem(&reply, buf->data, buf->len);
    if (bt_mesh_ext_model_send(model, ctx, &reply, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Solicitation PDU RPL Items Status");
    }
}
