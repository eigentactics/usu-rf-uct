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

_Static_assert(sizeof(struct net_buf_simple) == 12, "Expected RV32 buffer layout");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "Unexpected len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "Unexpected size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "Unexpected backing pointer offset");

extern const void *bt_mesh_get_sar_receiver(void);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern int bt_mesh_ext_model_send(const struct bt_mesh_model *,
                                  struct bt_mesh_msg_ctx *,
                                  struct net_buf_simple *,
                                  const struct bt_mesh_send_cb *, void *);

/*
 * Bind this symbol to .LC0 from sar_srv.c.o when linking the replacement.
 * The disassembly gives the relocation but not the contents of the string.
 */
static const char send_sar_receiver_status_lc0[] = "Failed to send SAR Receiver Status";

uintptr_t send_sar_receiver_status(const struct bt_mesh_model *model,
                                  struct bt_mesh_msg_ctx *ctx)
{
    const unsigned char *receiver = bt_mesh_get_sar_receiver();
    _Alignas(8) uint8_t storage[9];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x8071));
    bt_mesh_ext_buf_simple_add_u8(&msg, receiver[0]);
    bt_mesh_ext_buf_simple_add_u8(&msg, receiver[1]);
    bt_mesh_ext_buf_simple_add_u8(&msg, (uint8_t)(receiver[2] & 3u));

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) == 0)
        return 0;

    /* Preserve the raw a0 left by the logger without assuming a C return type. */
    register uintptr_t result __asm__("a0") =
        (uintptr_t)send_sar_receiver_status_lc0;
    __asm__ volatile (
        "call bt_mesh_lib_log_error"
        : "+r"(result)
        :
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return result;
}
