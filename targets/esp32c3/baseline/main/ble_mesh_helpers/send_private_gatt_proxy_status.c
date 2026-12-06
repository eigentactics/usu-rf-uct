/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct mesh_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
};

_Static_assert(sizeof(void *) == 4, "requires the RV32 ILP32 ABI");
_Static_assert(offsetof(struct mesh_buf_simple, len) == 4, "unexpected len offset");
_Static_assert(offsetof(struct mesh_buf_simple, size) == 6, "unexpected size offset");
_Static_assert(offsetof(struct mesh_buf_simple, storage) == 8, "unexpected storage offset");
_Static_assert(sizeof(struct mesh_buf_simple) == 12, "unexpected buffer layout");

extern const unsigned char *prb_srv;

extern void bt_mesh_ext_model_msg_init(struct mesh_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_u8(struct mesh_buf_simple *, uint8_t);
extern int bt_mesh_ext_model_send(void *, void *, struct mesh_buf_simple *,
                                  const void *, void *);

/* Capture the logger's outgoing a0, which the original epilogue leaves intact. */
extern int bt_mesh_lib_log_error(const char *, ...);

/*
 * The listing does not include the bytes at .LC5. When linking this as a
 * separate object, expose the original label or supply a link-visible .LC5
 * containing the exact original bytes.
 */

int send_private_gatt_proxy_status(void *model, void *ctx)
{
    _Alignas(4) uint8_t storage[7];
    struct mesh_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .storage = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, 0x8065u);

    const unsigned char *srv = prb_srv;
    bt_mesh_ext_buf_simple_add_u8(&msg, srv != NULL ? srv[6] : 2u);

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0)
        return bt_mesh_lib_log_error("Unable to send Private GATT Proxy Status");

    return 0;
}
