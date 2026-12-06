/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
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

_Static_assert(offsetof(struct net_buf_simple, len) == 4 &&
               offsetof(struct net_buf_simple, size) == 6 &&
               offsetof(struct net_buf_simple, __buf) == 8 &&
               sizeof(struct net_buf_simple) == 12,
               "Expected the RV32 ILP32 buffer layout");

extern const uint8_t *prb_srv;

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern void *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *, uint8_t);
extern int bt_mesh_ext_model_send(struct bt_mesh_model *,
                                  struct bt_mesh_msg_ctx *,
                                  struct net_buf_simple *,
                                  const void *, void *);

/*
 * The listing provides relocation names, not the string bytes. To link
 * this separately, expose the original objects under these names or
 * supply their exact contents. Local labels in the archive are not
 * visible to this translation unit by default.
 */
static const char missing_server_msg[] = "Private Beacon Server model is not supported.";
static const char send_failed_msg[] = "Unable to send Private Beacon Status";

/* Read the RV32 a0 register left by the logger on the failure path. */
extern int log_error_a0(const char *, ...) __asm__("bt_mesh_lib_log_error");

int send_private_beacon_status(struct bt_mesh_model *model,
                               struct bt_mesh_msg_ctx *ctx)
{
    _Alignas(4) uint8_t storage[8];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof storage,
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x8062));

    const uint8_t *srv = prb_srv;
    bt_mesh_ext_buf_simple_add_u8(&msg, srv != NULL ? srv[4] : 0);

    srv = prb_srv;
    uint8_t interval = 0;
    if (srv != NULL)
        interval = srv[5];
    else
        (void)log_error_a0(missing_server_msg);

    bt_mesh_ext_buf_simple_add_u8(&msg, interval);

    int result = bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL);
    if (result != 0)
        return log_error_a0(send_failed_msg);
    return result;
}
