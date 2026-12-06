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

_Static_assert(sizeof(struct net_buf_simple) == 12, "Expected RV32 ILP32 layout");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "Wrong len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "Wrong size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "Wrong backing pointer offset");

extern const uint8_t *bt_mesh_get_sar_transmitter(void);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern int bt_mesh_ext_model_send(const struct bt_mesh_model *,
                                  struct bt_mesh_msg_ctx *,
                                  struct net_buf_simple *,
                                  const struct bt_mesh_send_cb *, void *);

/*
 * The listing gives the relocation to .LC2, but not its bytes. The link
 * must expose that original constant as .LC2, or supply its exact bytes
 * under that symbol if the original object is not retained.
 */
static const char sar_transmitter_status_error[] = "Failed to send SAR Transmitter Status";

/* Capture the logger's outgoing a0, which the original returns unchanged. */
extern int sar_log_error_a0(const char *, ...) __asm__("bt_mesh_lib_log_error");

int send_sar_transmitter_status(const struct bt_mesh_model *model,
                                struct bt_mesh_msg_ctx *ctx)
{
    const uint8_t *sar = bt_mesh_get_sar_transmitter();
    _Alignas(4) uint8_t storage[10];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof storage,
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x806e));
    bt_mesh_ext_buf_simple_add_u8(&msg, sar[0]);
    bt_mesh_ext_buf_simple_add_u8(&msg, sar[1]);
    bt_mesh_ext_buf_simple_add_u8(&msg, sar[2]);
    bt_mesh_ext_buf_simple_add_u8(&msg, (uint8_t)(sar[3] & 0x0f));

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0)
        return sar_log_error_a0(sar_transmitter_status_error);

    return 0;
}
