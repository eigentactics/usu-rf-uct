/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

_Static_assert(sizeof(struct net_buf_simple) == 12, "Expected RV32 ILP32");
_Static_assert(offsetof(struct net_buf_simple, len) == 4, "Unexpected len offset");
_Static_assert(offsetof(struct net_buf_simple, size) == 6, "Unexpected size offset");
_Static_assert(offsetof(struct net_buf_simple, __buf) == 8, "Unexpected buffer offset");

extern void *brc_srv;

extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *, uint32_t);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *, uint16_t);
extern int bt_mesh_ext_model_send(void *, void *, struct net_buf_simple *,
                                 const void *, void *);

/*
 * The listing does not include the bytes at .LC0. Supply those exact bytes,
 * including the terminating NUL, under this symbol when linking.
 */
static const char bridging_table_size_get_lc0[] = "Unable to send Bridging Table Size Status";

/*
 * This ABI-level declaration captures the value left in a0 by the logger.
 * The original error path returns without restoring the send result to a0.
 */
extern int log_error_a0(const char *, ...)
    __asm__("bt_mesh_lib_log_error");

int bridging_table_size_get(void *model, void *ctx)
{
    uint8_t storage[8];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    bt_mesh_ext_model_msg_init(&msg, UINT32_C(0x80bc));

    const unsigned char *srv = brc_srv;
    uint16_t table_size = 0;
    if (srv != NULL) {
        memcpy(&table_size, srv + 6, sizeof(table_size));
    }

    bt_mesh_ext_buf_simple_add_le16(&msg, table_size);

    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) == 0) {
        return 0;
    }

    return log_error_a0(bridging_table_size_get_lc0);
}
